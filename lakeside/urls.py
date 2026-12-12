from django.contrib import admin
from django.urls import path

from orders import views


urlpatterns = [
    path("", views.storefront, name="storefront"),
    path("admin/", admin.site.urls),
    path("staff/", views.staff_dashboard, name="staff-dashboard"),
    path("staff/orders/<int:order_id>/", views.staff_order_detail, name="staff-order-detail"),
    path("staff/orders/<int:order_id>/receipt/", views.order_receipt, name="order-receipt"),
    path("api/cars/", views.car_list, name="car-list"),
    path("api/auth/register/", views.register, name="register"),
    path("api/auth/login/", views.customer_login, name="customer-login"),
    path("api/auth/logout/", views.customer_logout, name="customer-logout"),
    path("api/auth/me/", views.profile, name="profile"),
    path("api/bookings/", views.bookings, name="bookings"),
    path("api/bookings/<int:order_id>/", views.booking_detail, name="booking-detail"),
    path("api/bookings/<int:order_id>/cancel/", views.cancel_booking, name="cancel-booking"),
    path("api/notifications/", views.notifications, name="notifications"),
    path("api/notifications/<int:notification_id>/read/", views.notification_read, name="notification-read"),
]
