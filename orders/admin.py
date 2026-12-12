from django.contrib import admin

from .models import (
    Booking,
    BusinessSettings,
    CustomerNotification,
    CustomerProfile,
    PaymentRecord,
    Vehicle,
)


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "manufacturer",
        "model_name",
        "category",
        "daily_rate",
        "weekly_rate",
        "seats",
        "is_available",
    )
    list_filter = ("category", "is_available")
    search_fields = ("name", "description")
    list_editable = ("is_available",)


class PaymentRecordInline(admin.TabularInline):
    model = PaymentRecord
    extra = 0
    readonly_fields = (
        "booking",
        "amount",
        "method",
        "confirmed_by",
        "reference",
        "confirmed_at",
    )

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "customer_name",
        "vehicle",
        "pickup_at",
        "total_amount",
        "status",
        "payment_status",
    )
    list_filter = ("status", "payment_status", "created_at")
    search_fields = ("order_number", "customer_name", "customer_phone", "customer__email")
    readonly_fields = (
        "order_number",
        "idempotency_key",
        "customer",
        "vehicle",
        "customer_name",
        "customer_phone",
        "pickup_at",
        "return_at",
        "rental_days",
        "with_driver",
        "pickup_location",
        "notes",
        "daily_rate",
        "driver_fee",
        "total_amount",
        "status",
        "payment_status",
        "payment_method",
        "created_at",
        "updated_at",
    )
    inlines = (PaymentRecordInline,)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "address")
    search_fields = ("user__email", "user__first_name", "user__last_name", "phone")


@admin.register(PaymentRecord)
class PaymentRecordAdmin(admin.ModelAdmin):
    list_display = ("booking", "amount", "method", "confirmed_by", "confirmed_at")
    readonly_fields = (
        "booking",
        "amount",
        "method",
        "confirmed_by",
        "reference",
        "confirmed_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CustomerNotification)
class CustomerNotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "booking", "message", "is_read", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("user__email", "message", "booking__order_number")
    readonly_fields = ("created_at",)


@admin.register(BusinessSettings)
class BusinessSettingsAdmin(admin.ModelAdmin):
    list_display = ("business_name", "phone", "email", "updated_at")

    def has_add_permission(self, request):
        return not BusinessSettings.objects.exists() and super().has_add_permission(request)


admin.site.site_header = "Lakeside Car Hire Administration"
admin.site.site_title = "Lakeside Admin"
admin.site.index_title = "Bookings, fleet, customers and settings"
