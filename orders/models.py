import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


def new_order_number():
    return f"LCH-{timezone.localdate():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"


class Vehicle(models.Model):
    class Category(models.TextChoices):
        SEDAN = "sedan", "Sedan"
        MPV = "mpv", "MPV"
        SUV = "suv", "SUV"
        VAN = "van", "Van"

    name = models.CharField(max_length=120, unique=True)
    manufacturer = models.CharField(max_length=80, blank=True, default="")
    model_name = models.CharField(max_length=80, blank=True, default="")
    category = models.CharField(max_length=16, choices=Category.choices)
    seats = models.PositiveSmallIntegerField()
    transmission = models.CharField(max_length=30, default="Automatic")
    fuel_type = models.CharField(max_length=30, default="Petrol")
    daily_rate = models.PositiveIntegerField()
    weekly_rate = models.PositiveIntegerField()
    image_url = models.URLField(max_length=500)
    glb_url = models.URLField(max_length=500, blank=True)
    description = models.CharField(max_length=240)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["daily_rate", "name"]

    def __str__(self):
        return self.name


class CustomerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, related_name="customer_profile", on_delete=models.CASCADE
    )
    phone = models.CharField(max_length=32)
    address = models.CharField(max_length=240, blank=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.email


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        REJECTED = "rejected", "Rejected"
        CONFIRMED = "confirmed", "Confirmed"
        PROCESSING = "processing", "Processing"
        READY = "ready", "Ready"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        PAID = "paid", "Manually confirmed"
        REFUNDED = "refunded", "Refunded"

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        MANUAL = "manual", "Manual confirmation"

    order_number = models.CharField(max_length=24, unique=True, default=new_order_number)
    idempotency_key = models.UUIDField(unique=True, null=True, blank=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="bookings",
        on_delete=models.PROTECT,
    )
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="bookings")
    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=32)
    pickup_at = models.DateTimeField()
    return_at = models.DateTimeField()
    rental_days = models.PositiveSmallIntegerField()
    with_driver = models.BooleanField(default=False)
    pickup_location = models.CharField(max_length=240)
    dropoff_location = models.CharField(max_length=240, blank=True)
    notes = models.TextField(blank=True, max_length=1000)
    daily_rate = models.PositiveIntegerField()
    driver_fee = models.PositiveIntegerField(default=0)
    total_amount = models.PositiveIntegerField()
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    payment_status = models.CharField(
        max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID
    )
    payment_method = models.CharField(
        max_length=16, choices=PaymentMethod.choices, default=PaymentMethod.MANUAL
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.order_number


class PaymentRecord(models.Model):
    booking = models.ForeignKey(Booking, related_name="payments", on_delete=models.CASCADE)
    amount = models.PositiveIntegerField()
    method = models.CharField(max_length=16, choices=Booking.PaymentMethod.choices)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    reference = models.CharField(max_length=100, blank=True)
    confirmed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-confirmed_at"]


class CustomerNotification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="customer_notifications", on_delete=models.CASCADE
    )
    booking = models.ForeignKey(
        Booking, related_name="notifications", on_delete=models.CASCADE, null=True, blank=True
    )
    message = models.CharField(max_length=240)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class BusinessSettings(models.Model):
    business_name = models.CharField(max_length=120, default="Lakeside Car Hire Kisumu")
    phone = models.CharField(max_length=32, default="0111 528 563")
    email = models.EmailField(default="lakesidecarhire.kisumu@gmail.com")
    address = models.CharField(max_length=240, default="Tom Mboya Estate, Kisumu")
    driver_fee_per_day = models.PositiveIntegerField(default=2000)
    manual_payment_instructions = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.business_name
