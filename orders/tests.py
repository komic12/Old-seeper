import json
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db.utils import OperationalError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Booking, CustomerNotification, CustomerProfile, PaymentRecord, Vehicle

User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class BookingWorkflowTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username="customer@example.com",
            email="customer@example.com",
            password="Strong-test-password-2026",
            first_name="Casey",
            last_name="Customer",
        )
        CustomerProfile.objects.create(user=self.customer, phone="0712345678")
        self.staff = User.objects.create_user(
            username="staff@example.com",
            email="staff@example.com",
            password="Strong-test-password-2026",
            is_staff=True,
        )
        self.vehicle = Vehicle.objects.get(name="Toyota Fielder")
        self.pickup = timezone.localdate() + timedelta(days=5)
        self.payload = {
            "vehicle_id": self.vehicle.pk,
            "pickup_date": self.pickup.isoformat(),
            "pickup_time": "09:00",
            "return_date": (self.pickup + timedelta(days=2)).isoformat(),
            "return_time": "09:00",
            "with_driver": True,
            "pickup_location": "Kisumu Airport KSM",
            "notes": "Flight KQ 123",
        }
        self.key = str(uuid.uuid4())
        self.customer_client = Client()
        self.customer_client.force_login(self.customer)

    def post_booking(self, client=None, payload=None, key=None):
        return (client or self.customer_client).post(
            reverse("bookings"),
            data=json.dumps(payload if payload is not None else self.payload),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=key or self.key,
        )

    def test_storefront_and_searchable_fleet_are_database_backed(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"csrf-token", page.content)
        response = self.client.get(reverse("car-list"), {"q": "Fielder", "category": "sedan"})
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual([car["name"] for car in result["cars"]], ["Toyota Fielder"])
        self.assertEqual(result["driver_fee_per_day"], 2000)

    def test_premium_fleet_and_vehicle_detail_pages_load(self):
        fleet = self.client.get(reverse("fleet"))
        self.assertEqual(fleet.status_code, 200)
        self.assertContains(fleet, "root")
        detail = self.client.get(reverse("vehicle-detail", args=[self.vehicle.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Loading Lakeside")

    def test_customer_dashboard_is_private_and_password_reset_is_available(self):
        anonymous = self.client.get(reverse("customer-dashboard"))
        self.assertEqual(anonymous.status_code, 200)
        self.assertContains(anonymous, "root")
        authenticated = self.customer_client.get(reverse("customer-dashboard"))
        self.assertEqual(authenticated.status_code, 200)
        self.assertContains(authenticated, "root")
        reset = self.client.get(reverse("password_reset"))
        self.assertEqual(reset.status_code, 200)
        self.assertContains(reset, "Reset your password")

    def test_customers_can_log_in_and_log_out_with_session_auth(self):
        client = Client()
        login = client.post(
            reverse("customer-login"),
            data=json.dumps(
                {"email": self.customer.email, "password": "Strong-test-password-2026"}
            ),
            content_type="application/json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(client.get(reverse("profile")).json()["customer"]["email"], self.customer.email)
        self.assertEqual(client.post(reverse("customer-logout")).status_code, 200)
        self.assertEqual(client.get(reverse("profile")).status_code, 401)

    def test_booking_persists_price_snapshot_and_is_idempotent(self):
        response = self.post_booking()
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(body["created"])
        self.assertEqual(body["booking"]["total_amount"], 12000)
        self.assertEqual(body["booking"]["status"], Booking.Status.PENDING)
        booking = Booking.objects.get()
        self.assertEqual(booking.customer, self.customer)
        self.assertEqual(booking.customer_phone, "0712345678")
        self.assertEqual(booking.daily_rate, 4000)
        self.assertEqual(booking.rental_days, 2)

        duplicate = self.post_booking()
        self.assertEqual(duplicate.status_code, 200)
        self.assertFalse(duplicate.json()["created"])
        self.assertEqual(Booking.objects.count(), 1)

    def test_customer_registration_hashes_password_and_never_grants_staff(self):
        client = Client()
        response = client.post(
            reverse("register"),
            data=json.dumps(
                {
                    "first_name": "New",
                    "last_name": "Customer",
                    "email": "new@example.com",
                    "phone": "0700000000",
                    "password": "Strong-test-password-2026",
                    "is_staff": True,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="new@example.com")
        self.assertFalse(user.is_staff)
        self.assertNotEqual(user.password, "Strong-test-password-2026")
        self.assertEqual(response.json()["customer"]["phone"], "0700000000")

    def test_other_customer_cannot_read_or_cancel_booking(self):
        booking = Booking.objects.create(
            customer=self.customer,
            vehicle=self.vehicle,
            customer_name="Casey Customer",
            customer_phone="0712345678",
            pickup_at=timezone.now() + timedelta(days=5),
            return_at=timezone.now() + timedelta(days=6),
            rental_days=1,
            pickup_location="Office",
            daily_rate=4000,
            total_amount=4000,
        )
        other = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="Strong-test-password-2026",
        )
        client = Client()
        client.force_login(other)
        self.assertEqual(client.get(reverse("booking-detail", args=[booking.pk])).status_code, 404)
        self.assertEqual(client.post(reverse("cancel-booking", args=[booking.pk])).status_code, 404)

    def test_order_requires_auth_valid_dates_and_idempotency_key(self):
        anonymous = Client()
        self.assertEqual(anonymous.get(reverse("bookings")).status_code, 401)
        self.assertEqual(self.post_booking(key="not-a-uuid").status_code, 400)
        invalid = dict(self.payload, return_date=self.pickup.isoformat())
        self.assertEqual(self.post_booking(payload=invalid).status_code, 400)
        self.assertEqual(Booking.objects.count(), 0)

    def test_overlapping_vehicle_booking_is_rejected(self):
        self.assertEqual(self.post_booking().status_code, 201)
        overlap = dict(
            self.payload,
            pickup_date=(self.pickup + timedelta(days=1)).isoformat(),
            return_date=(self.pickup + timedelta(days=3)).isoformat(),
        )
        response = self.post_booking(payload=overlap, key=str(uuid.uuid4()))
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Booking.objects.count(), 1)

    def test_idempotency_key_cannot_be_reused_by_another_customer(self):
        self.assertEqual(self.post_booking().status_code, 201)
        other = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="Strong-test-password-2026",
        )
        client = Client()
        client.force_login(other)
        response = self.post_booking(client=client)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Booking.objects.count(), 1)

    def test_customer_can_cancel_only_their_pending_booking(self):
        booking = Booking.objects.create(
            customer=self.customer,
            vehicle=self.vehicle,
            customer_name="Casey Customer",
            customer_phone="0712345678",
            pickup_at=timezone.now() + timedelta(days=5),
            return_at=timezone.now() + timedelta(days=6),
            rental_days=1,
            pickup_location="Office",
            daily_rate=4000,
            total_amount=4000,
        )
        response = self.customer_client.post(reverse("cancel-booking", args=[booking.pk]))
        self.assertEqual(response.status_code, 200)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(CustomerNotification.objects.count(), 1)
        self.assertEqual(
            self.customer_client.post(reverse("cancel-booking", args=[booking.pk])).status_code,
            409,
        )

    def test_staff_workflow_notifies_customer_and_confirms_payment_manually(self):
        response = self.post_booking()
        booking_id = response.json()["booking"]["id"]
        staff_client = Client()
        staff_client.force_login(self.staff)
        self.assertEqual(staff_client.get(reverse("staff-dashboard")).status_code, 200)
        for status in (
            Booking.Status.CONFIRMED,
            Booking.Status.PROCESSING,
            Booking.Status.READY,
            Booking.Status.COMPLETED,
        ):
            updated = staff_client.post(
                reverse("staff-order-detail", args=[booking_id]),
                {"status": status},
            )
            self.assertEqual(updated.status_code, 200)

        paid = staff_client.post(
            reverse("staff-order-detail", args=[booking_id]),
            {"payment_status": Booking.PaymentStatus.PAID, "reference": "cash-001"},
        )
        self.assertEqual(paid.status_code, 200)
        booking = Booking.objects.get(pk=booking_id)
        self.assertEqual(booking.status, Booking.Status.COMPLETED)
        self.assertEqual(booking.payment_status, Booking.PaymentStatus.PAID)
        self.assertEqual(PaymentRecord.objects.get().reference, "cash-001")
        self.assertEqual(CustomerNotification.objects.filter(user=self.customer).count(), 6)

        history = self.customer_client.get(reverse("bookings")).json()["bookings"]
        self.assertEqual(history[0]["status"], Booking.Status.COMPLETED)
        self.assertEqual(
            self.customer_client.get(reverse("notifications")).json()["unread"], 6
        )

    def test_customer_cannot_access_staff_dashboard(self):
        response = self.customer_client.get(reverse("staff-dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_api_returns_clear_database_unavailable_response(self):
        with patch("orders.views.Vehicle.objects.filter", side_effect=OperationalError("offline")):
            response = self.customer_client.get(reverse("car-list"))
        self.assertEqual(response.status_code, 503)
        self.assertIn("database", response.json()["error"].lower())

    def test_csrf_is_required_for_authenticated_mutations(self):
        client = Client(enforce_csrf_checks=True)
        page = client.get("/")
        self.assertEqual(page.status_code, 200)
        csrf = client.cookies["csrftoken"].value
        client.force_login(self.customer)
        without_csrf = self.post_booking(client=client)
        self.assertEqual(without_csrf.status_code, 403)
        response = client.post(
            reverse("bookings"),
            data=json.dumps(self.payload),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=self.key,
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 201)
