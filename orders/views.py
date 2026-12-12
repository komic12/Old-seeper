import json
import math
import uuid
import os
import json as json_module
from datetime import date, datetime, time, timedelta
from functools import wraps

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Q, Sum
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import (
    Booking,
    BusinessSettings,
    CustomerNotification,
    CustomerProfile,
    PaymentRecord,
    Vehicle,
)

User = get_user_model()


def api_database_errors(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        try:
            response = view(request, *args, **kwargs)
        except DatabaseError:
            response = JsonResponse(
                {"error": "The database is temporarily unavailable. Please try again."},
                status=503,
            )
        response["Cache-Control"] = "no-store"
        return response

    return wrapped


def _json_body(request):
    try:
        body = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse({"error": "Request body must be valid JSON."}, status=400)
    if not isinstance(body, dict):
        return None, JsonResponse({"error": "Request body must be a JSON object."}, status=400)
    return body, None


def _auth_required(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Please sign in to continue."}, status=401)
    if not request.user.is_active:
        return JsonResponse({"error": "This account is inactive."}, status=403)
    return None


def _profile_json(user):
    profile, _ = CustomerProfile.objects.get_or_create(user=user, defaults={"phone": ""})
    return {
        "id": user.pk,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "phone": profile.phone,
        "address": profile.address,
    }


def _booking_json(booking):
    return {
        "id": booking.pk,
        "order_number": booking.order_number,
        "vehicle": booking.vehicle.name,
        "vehicle_image": booking.vehicle.image_url,
        "pickup_at": booking.pickup_at.isoformat(),
        "return_at": booking.return_at.isoformat(),
        "rental_days": booking.rental_days,
        "with_driver": booking.with_driver,
        "pickup_location": booking.pickup_location,
        "dropoff_location": booking.dropoff_location,
        "notes": booking.notes,
        "daily_rate": booking.daily_rate,
        "driver_fee": booking.driver_fee,
        "total_amount": booking.total_amount,
        "status": booking.status,
        "status_label": booking.get_status_display(),
        "payment_status": booking.payment_status,
        "payment_status_label": booking.get_payment_status_display(),
        "payment_method": booking.get_payment_method_display(),
        "created_at": booking.created_at.isoformat(),
    }


def _staff_required(view):
    return user_passes_test(
        lambda user: user.is_active and user.is_staff,
        login_url="/",
        redirect_field_name=None,
    )(view)


def react_app(request, *args, **kwargs):
    manifest_path = os.path.join(
        settings.BASE_DIR, "static", "react", ".vite", "manifest.json"
    )
    entry = None
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as manifest_file:
                entry = json_module.load(manifest_file).get("index.html")
        except (OSError, json_module.JSONDecodeError):
            entry = None
    if entry:
        context = {
            "react_js": entry["file"],
            "react_css": entry.get("css", []),
        }
    else:
        context = {"react_js": "", "react_css": []}
    return render(request, "react_index.html", context)


@ensure_csrf_cookie
@require_GET
def storefront(request):
    return react_app(request)


@require_GET
def fleet(request):
    vehicles = Vehicle.objects.filter(is_available=True)
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    sort = request.GET.get("sort", "recommended")
    if query:
        vehicles = vehicles.filter(
            Q(name__icontains=query)
            | Q(manufacturer__icontains=query)
            | Q(model_name__icontains=query)
            | Q(description__icontains=query)
        )
    if category in Vehicle.Category.values:
        vehicles = vehicles.filter(category=category)
    try:
        if min_price:
            vehicles = vehicles.filter(daily_rate__gte=int(min_price))
        if max_price:
            vehicles = vehicles.filter(daily_rate__lte=int(max_price))
    except ValueError:
        pass
    if sort == "price_low":
        vehicles = vehicles.order_by("daily_rate")
    elif sort == "price_high":
        vehicles = vehicles.order_by("-daily_rate")
    elif sort == "name":
        vehicles = vehicles.order_by("name")
    return render(
        request,
        "fleet.html",
        {
            "vehicles": vehicles,
            "categories": Vehicle.Category.choices,
            "filters": {
                "q": query,
                "category": category,
                "min_price": min_price,
                "max_price": max_price,
                "sort": sort,
            },
        },
    )


@require_GET
def vehicle_detail(request, vehicle_id):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_id, is_available=True)
    occupied = (
        Booking.objects.filter(
            vehicle=vehicle,
            status__in=[
                Booking.Status.PENDING,
                Booking.Status.CONFIRMED,
                Booking.Status.PROCESSING,
                Booking.Status.READY,
            ],
        )
        .exclude(pickup_at__isnull=True)
        .values_list("pickup_at", "return_at")
    )
    unavailable_ranges = [
        {
            "from": pickup.date().isoformat(),
            "to": returned.date().isoformat(),
        }
        for pickup, returned in occupied
    ]
    return render(
        request,
        "vehicle_detail.html",
        {
            "vehicle": vehicle,
            "unavailable_ranges": unavailable_ranges,
            "related_vehicles": Vehicle.objects.filter(
                is_available=True, category=vehicle.category
            ).exclude(pk=vehicle.pk)[:3],
        },
    )


@require_GET
def customer_dashboard(request):
    error = _auth_required(request)
    if error:
        return render(request, "dashboard.html", {"authenticated": False})
    bookings = request.user.bookings.select_related("vehicle")
    counts = {
        status: bookings.filter(status=status).count()
        for status in [
            Booking.Status.PENDING,
            Booking.Status.CONFIRMED,
            Booking.Status.PROCESSING,
            Booking.Status.COMPLETED,
            Booking.Status.CANCELLED,
        ]
    }
    return render(
        request,
        "dashboard.html",
        {
            "authenticated": True,
            "customer": _profile_json(request.user),
            "bookings": bookings,
            "counts": counts,
            "notifications": request.user.customer_notifications.select_related("booking")[:20],
        },
    )


@api_database_errors
@require_GET
def car_list(request):
    cars = Vehicle.objects.filter(is_available=True)
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    if query:
        cars = cars.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category in Vehicle.Category.values:
        cars = cars.filter(category=category)
    business_settings = BusinessSettings.objects.first()
    return JsonResponse(
        {
            "driver_fee_per_day": (
                business_settings.driver_fee_per_day if business_settings else 2000
            ),
            "business": {
                "name": business_settings.business_name if business_settings else "Lakeside Car Hire Kisumu",
                "phone": business_settings.phone if business_settings else "0111 528 563",
                "email": business_settings.email if business_settings else "lakesidecarhire.kisumu@gmail.com",
                "address": business_settings.address if business_settings else "Tom Mboya Estate, Kisumu",
            },
            "cars": [
                {
                    "id": car.pk,
                    "name": car.name,
                    "category": car.get_category_display(),
                    "category_key": car.category,
                    "seats": car.seats,
                    "manufacturer": car.manufacturer,
                    "model": car.model_name,
                    "transmission": car.transmission,
                    "fuel": car.fuel_type,
                    "price": car.daily_rate,
                    "week": car.weekly_rate,
                    "img": car.image_url,
                    "glb": car.glb_url,
                    "use": car.description,
                }
                for car in cars
            ]
        }
    )


@api_database_errors
@require_POST
def register(request):
    body, error = _json_body(request)
    if error:
        return error
    first_name = str(body.get("first_name", "")).strip()
    last_name = str(body.get("last_name", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    phone = str(body.get("phone", "")).strip()
    password = body.get("password", "")
    if not first_name or not last_name or not email or not phone:
        return JsonResponse({"error": "Name, email, phone and password are required."}, status=400)
    if len(first_name) > 150 or len(last_name) > 150 or len(phone) > 32:
        return JsonResponse({"error": "One or more fields exceed the allowed length."}, status=400)
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({"error": "Enter a valid email address."}, status=400)
    if not isinstance(password, str):
        return JsonResponse({"error": "Password must be text."}, status=400)
    if User.objects.filter(email__iexact=email).exists():
        return JsonResponse({"error": "An account with this email already exists."}, status=409)
    try:
        validate_password(
            password,
            User(
                username=email,
                email=email,
                first_name=first_name,
                last_name=last_name,
            ),
        )
    except ValidationError as exc:
        return JsonResponse({"error": " ".join(exc.messages)}, status=400)
    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            CustomerProfile.objects.create(user=user, phone=phone)
    except IntegrityError:
        return JsonResponse({"error": "An account with this email already exists."}, status=409)
    login(request, user)
    return JsonResponse({"customer": _profile_json(user)}, status=201)


@api_database_errors
@require_POST
def customer_login(request):
    body, error = _json_body(request)
    if error:
        return error
    email = str(body.get("email", "")).strip().lower()
    password = body.get("password", "")
    if not email or not isinstance(password, str) or not password:
        return JsonResponse({"error": "Email and password are required."}, status=400)
    user = authenticate(request, username=email, password=password)
    if user is None or not user.is_active or user.is_staff:
        return JsonResponse({"error": "Email or password is incorrect."}, status=401)
    login(request, user)
    return JsonResponse({"customer": _profile_json(user)})


@api_database_errors
@require_POST
def customer_logout(request):
    logout(request)
    return JsonResponse({"ok": True})


@api_database_errors
@require_http_methods(["GET", "PATCH"])
def profile(request):
    error = _auth_required(request)
    if error:
        return error
    if request.method == "GET":
        return JsonResponse({"customer": _profile_json(request.user)})

    body, error = _json_body(request)
    if error:
        return error
    first_name = str(body.get("first_name", request.user.first_name)).strip()
    last_name = str(body.get("last_name", request.user.last_name)).strip()
    phone = str(body.get("phone", "")).strip()
    address = str(body.get("address", "")).strip()
    if not first_name or not last_name or not phone:
        return JsonResponse({"error": "First name, last name and phone are required."}, status=400)
    if len(first_name) > 150 or len(last_name) > 150 or len(phone) > 32 or len(address) > 240:
        return JsonResponse({"error": "One or more fields exceed the allowed length."}, status=400)
    request.user.first_name = first_name
    request.user.last_name = last_name
    request.user.save(update_fields=["first_name", "last_name"])
    customer_profile, _ = CustomerProfile.objects.get_or_create(
        user=request.user, defaults={"phone": phone}
    )
    customer_profile.phone = phone
    customer_profile.address = address
    customer_profile.save(update_fields=["phone", "address"])
    return JsonResponse({"customer": _profile_json(request.user)})


def _parse_booking_dates(body):
    try:
        pickup_date = datetime.strptime(str(body.get("pickup_date", "")), "%Y-%m-%d").date()
        return_date = datetime.strptime(str(body.get("return_date", "")), "%Y-%m-%d").date()
        pickup_time = time.fromisoformat(str(body.get("pickup_time", "")))
        return_time = time.fromisoformat(str(body.get("return_time", "")))
    except ValueError:
        raise ValueError("Provide valid pickup and return dates and times.")
    pickup_at = timezone.make_aware(
        datetime.combine(pickup_date, pickup_time), timezone.get_current_timezone()
    )
    return_at = timezone.make_aware(
        datetime.combine(return_date, return_time), timezone.get_current_timezone()
    )
    if pickup_at < timezone.now():
        raise ValueError("Pickup must be in the future.")
    if return_at <= pickup_at:
        raise ValueError("Return must be after pickup.")
    days = max(1, math.ceil((return_at - pickup_at).total_seconds() / 86400))
    if days > 30:
        raise ValueError("Online bookings can be up to 30 days long.")
    return pickup_at, return_at, days


@api_database_errors
@require_http_methods(["GET", "POST"])
def bookings(request):
    error = _auth_required(request)
    if error:
        return error
    if request.method == "GET":
        return JsonResponse(
            {"bookings": [_booking_json(item) for item in request.user.bookings.select_related("vehicle")]}
        )

    body, error = _json_body(request)
    if error:
        return error
    try:
        key = uuid.UUID(request.headers.get("Idempotency-Key", ""))
    except (ValueError, AttributeError):
        return JsonResponse({"error": "A valid Idempotency-Key is required."}, status=400)
    existing = Booking.objects.filter(idempotency_key=key).first()
    if existing:
        if existing.customer_id != request.user.pk:
            return JsonResponse({"error": "This request key has already been used."}, status=409)
        return JsonResponse({"booking": _booking_json(existing), "created": False})

    try:
        vehicle_id = int(body.get("vehicle_id"))
        vehicle = Vehicle.objects.get(pk=vehicle_id, is_available=True)
    except (TypeError, ValueError, Vehicle.DoesNotExist):
        return JsonResponse({"error": "Select an available vehicle."}, status=400)
    try:
        pickup_at, return_at, days = _parse_booking_dates(body)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    pickup_location = str(body.get("pickup_location", "")).strip()
    if pickup_location == "Custom Location":
        pickup_location = str(body.get("custom_location", "")).strip()
        if not pickup_location.startswith(("https://", "http://")):
            return JsonResponse({"error": "Provide a valid map link for the custom pickup."}, status=400)
    if not pickup_location or len(pickup_location) > 240:
        return JsonResponse({"error": "Choose a pickup location."}, status=400)
    dropoff_location = str(body.get("dropoff_location", pickup_location)).strip()
    if len(dropoff_location) > 240:
        return JsonResponse({"error": "Drop-off location is too long."}, status=400)
    notes = str(body.get("notes", "")).strip()
    if len(notes) > 1000:
        return JsonResponse({"error": "Notes must be 1,000 characters or fewer."}, status=400)
    with_driver = body.get("with_driver") is True
    settings_record = BusinessSettings.objects.first()
    driver_fee = settings_record.driver_fee_per_day if settings_record else 2000
    total = vehicle.daily_rate * days + (driver_fee * days if with_driver else 0)
    try:
        with transaction.atomic():
            vehicle = Vehicle.objects.select_for_update().get(pk=vehicle.pk, is_available=True)
            existing = Booking.objects.select_for_update().filter(idempotency_key=key).first()
            if existing:
                if existing.customer_id != request.user.pk:
                    return JsonResponse(
                        {"error": "This request key has already been used."}, status=409
                    )
                return JsonResponse({"booking": _booking_json(existing), "created": False})
            if Booking.objects.filter(
                vehicle=vehicle,
                status__in=[
                    Booking.Status.PENDING,
                    Booking.Status.CONFIRMED,
                    Booking.Status.PROCESSING,
                    Booking.Status.READY,
                ],
                pickup_at__lt=return_at,
                return_at__gt=pickup_at,
            ).exists():
                return JsonResponse(
                    {
                        "error": (
                            "This vehicle is already requested for part of those dates. "
                            "Please choose another date."
                        )
                    },
                    status=409,
                )
            booking = Booking.objects.create(
                idempotency_key=key,
                customer=request.user,
                vehicle=vehicle,
                customer_name=request.user.get_full_name(),
                customer_phone=getattr(
                    getattr(request.user, "customer_profile", None), "phone", ""
                ),
                pickup_at=pickup_at,
                return_at=return_at,
                rental_days=days,
                with_driver=with_driver,
                pickup_location=pickup_location,
                dropoff_location=dropoff_location,
                notes=notes,
                daily_rate=vehicle.daily_rate,
                driver_fee=driver_fee if with_driver else 0,
                total_amount=total,
            )
            CustomerNotification.objects.create(
                user=request.user,
                booking=booking,
                message=f"Booking {booking.order_number} was received and is pending confirmation.",
            )
    except Vehicle.DoesNotExist:
        return JsonResponse({"error": "This vehicle is no longer available."}, status=409)
    except IntegrityError:
        existing = Booking.objects.filter(idempotency_key=key, customer=request.user).first()
        if existing:
            return JsonResponse({"booking": _booking_json(existing), "created": False})
        return JsonResponse({"error": "This booking request has already been submitted."}, status=409)
    return JsonResponse({"booking": _booking_json(booking), "created": True}, status=201)


@api_database_errors
@require_GET
def booking_detail(request, order_id):
    error = _auth_required(request)
    if error:
        return error
    booking = get_object_or_404(
        Booking.objects.select_related("vehicle"), pk=order_id, customer=request.user
    )
    return JsonResponse({"booking": _booking_json(booking)})


@api_database_errors
@require_POST
def cancel_booking(request, order_id):
    error = _auth_required(request)
    if error:
        return error
    with transaction.atomic():
        booking = get_object_or_404(
            Booking.objects.select_for_update(), pk=order_id, customer=request.user
        )
        if booking.status != Booking.Status.PENDING:
            return JsonResponse(
                {"error": "Only pending bookings can be cancelled online. Contact us for help."},
                status=409,
            )
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status", "updated_at"])
        CustomerNotification.objects.create(
            user=request.user,
            booking=booking,
            message=f"Booking {booking.order_number} was cancelled.",
        )
    return JsonResponse({"booking": _booking_json(booking)})


@api_database_errors
@require_GET
def notifications(request):
    error = _auth_required(request)
    if error:
        return error
    items = request.user.customer_notifications.select_related("booking")[:50]
    return JsonResponse(
        {
            "unread": request.user.customer_notifications.filter(is_read=False).count(),
            "notifications": [
                {
                    "id": item.pk,
                    "message": item.message,
                    "is_read": item.is_read,
                    "created_at": item.created_at.isoformat(),
                    "order_number": item.booking.order_number if item.booking else None,
                }
                for item in items
            ],
        }
    )


@api_database_errors
@require_POST
def notification_read(request, notification_id):
    error = _auth_required(request)
    if error:
        return error
    notification = get_object_or_404(
        CustomerNotification, pk=notification_id, user=request.user
    )
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return JsonResponse({"ok": True})


@_staff_required
@require_GET
def staff_dashboard(request):
    orders = Booking.objects.select_related("customer", "vehicle")
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    payment_status = request.GET.get("payment_status", "")
    customer = request.GET.get("customer", "").strip()
    date_from = request.GET.get("date_from", "")
    date_to = request.GET.get("date_to", "")
    try:
        if date_from:
            date.fromisoformat(date_from)
        if date_to:
            date.fromisoformat(date_to)
    except ValueError:
        return HttpResponseBadRequest("Enter dates in YYYY-MM-DD format.")
    if date_from and date_to and date_from > date_to:
        return HttpResponseBadRequest("The start date must be on or before the end date.")
    if query:
        orders = orders.filter(
            Q(order_number__icontains=query)
            | Q(customer_name__icontains=query)
            | Q(customer_phone__icontains=query)
            | Q(customer__email__icontains=query)
            | Q(vehicle__name__icontains=query)
        )
    if status in Booking.Status.values:
        orders = orders.filter(status=status)
    if payment_status in Booking.PaymentStatus.values:
        orders = orders.filter(payment_status=payment_status)
    if customer:
        orders = orders.filter(Q(customer__email__icontains=customer) | Q(customer_name__icontains=customer))
    if date_from:
        orders = orders.filter(created_at__date__gte=date_from)
    if date_to:
        orders = orders.filter(created_at__date__lte=date_to)

    today = timezone.localdate()
    daily = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        daily.append(
            {
                "date": day.strftime("%a"),
                "count": Booking.objects.filter(created_at__date=day).count(),
                "revenue": Booking.objects.filter(
                    created_at__date=day, payment_status=Booking.PaymentStatus.PAID
                ).aggregate(value=Sum("total_amount"))["value"]
                or 0,
            }
        )
    context = {
        "orders": orders[:100],
        "filters": {
            "q": query,
            "status": status,
            "payment_status": payment_status,
            "customer": customer,
            "date_from": date_from,
            "date_to": date_to,
        },
        "status_choices": Booking.Status.choices,
        "payment_choices": Booking.PaymentStatus.choices,
        "total_orders": Booking.objects.count(),
        "today_orders": Booking.objects.filter(created_at__date=today).count(),
        "pending_orders": Booking.objects.filter(status=Booking.Status.PENDING).count(),
        "completed_orders": Booking.objects.filter(status=Booking.Status.COMPLETED).count(),
        "customers_count": User.objects.filter(is_staff=False).count(),
        "revenue": Booking.objects.filter(payment_status=Booking.PaymentStatus.PAID).aggregate(
            value=Sum("total_amount")
        )["value"]
        or 0,
        "recent_orders": Booking.objects.select_related("vehicle").order_by("-created_at")[:8],
        "daily": daily,
        "max_daily": max((item["count"] for item in daily), default=0) or 1,
        "max_daily_revenue": max((item["revenue"] for item in daily), default=0) or 1,
        "fleet_count": Vehicle.objects.count(),
        "available_fleet": Vehicle.objects.filter(is_available=True).count(),
    }
    return render(request, "staff_dashboard.html", context)


@_staff_required
@require_http_methods(["GET", "POST"])
def staff_order_detail(request, order_id):
    booking = get_object_or_404(
        Booking.objects.select_related("customer", "vehicle"), pk=order_id
    )
    if request.method == "POST":
        status = request.POST.get("status", "")
        payment_status = request.POST.get("payment_status", "")
        if status and status not in Booking.Status.values:
            return JsonResponse({"error": "Invalid booking status."}, status=400)
        if payment_status and payment_status not in Booking.PaymentStatus.values:
            return JsonResponse({"error": "Invalid payment status."}, status=400)
        with transaction.atomic():
            booking = Booking.objects.select_for_update().get(pk=order_id)
            old_status = booking.status
            old_payment_status = booking.payment_status
            if status:
                booking.status = status
            if payment_status == Booking.PaymentStatus.PAID and booking.payment_status != payment_status:
                booking.payment_status = payment_status
                PaymentRecord.objects.create(
                    booking=booking,
                    amount=booking.total_amount,
                    method=booking.payment_method,
                    confirmed_by=request.user,
                    reference=request.POST.get("reference", "").strip()[:100],
                )
            elif payment_status:
                booking.payment_status = payment_status
            booking.save()
            if status and status != old_status:
                CustomerNotification.objects.create(
                    user=booking.customer,
                    booking=booking,
                    message=(
                        f"Booking {booking.order_number} status changed to "
                        f"{booking.get_status_display()}."
                    ),
                )
            if (
                payment_status == Booking.PaymentStatus.PAID
                and payment_status != old_payment_status
            ):
                CustomerNotification.objects.create(
                    user=booking.customer,
                    booking=booking,
                    message=f"Payment for booking {booking.order_number} was manually confirmed.",
                )
        return render(
            request,
            "staff_order_detail.html",
            {"booking": booking, "saved": True, "status_choices": Booking.Status.choices,
             "payment_choices": Booking.PaymentStatus.choices},
        )
    return render(
        request,
        "staff_order_detail.html",
        {"booking": booking, "status_choices": Booking.Status.choices,
         "payment_choices": Booking.PaymentStatus.choices},
    )


@_staff_required
@require_GET
def order_receipt(request, order_id):
    booking = get_object_or_404(
        Booking.objects.select_related("customer", "vehicle"), pk=order_id
    )
    return render(request, "receipt.html", {"booking": booking})
