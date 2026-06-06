
             import africastalking
from django.http import HttpResponse
from django.urls import path
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.core.management import execute_from_command_line
import os

# Africa's Talking configuration
africastalking.initialize('your_username', 'your_api_key')  # Replace with your Africa's Talking username and API key

# USSD handler view
@csrf_exempt
def ussd_callback(request):
    phone_number = request.POST.get('phoneNumber')
    text = request.POST.get('text')

    # Start the response
    response = "CON Welcome to Kenya Power USSD Service\n"

    # Handle different user inputs based on the USSD flow
    if text == "":
        # First time accessing USSD menu
        response += "1. Check Balance\n"
        response += "2. Pay Bill\n"
        response += "3. Borrow Money (Okoa)\n"
        response += "4. Account Settings"
    elif text == "1":
        # User chose 'Check Balance'
        response = "CON Your balance is Ksh 1,000.00"
    elif text == "2":
        # User chose 'Pay Bill'
        response = "CON Enter your account number to pay the bill"
    elif text == "3":
        # User chose 'Borrow Money'
        response = "CON Enter the amount you wish to borrow"
    elif text == "4":
        # User chose 'Account Settings'
        response = "CON Enter your new PIN to update your settings"
    else:
        response = "END Invalid option selected."

    return HttpResponse(response)

# URL configuration for USSD callback
urlpatterns = [
    path('ussd/', ussd_callback, name='ussd_callback'),
]

# Basic Django settings (for running Django locally)
settings.configure(
    DEBUG=True,
    SECRET_KEY='your-secret-key',  # Use a real secret key
    ROOT_URLCONF=__name__,
    ALLOWED_HOSTS=['*'],
    DATABASES={
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': 'db.sqlite3',
        }
    },
    INSTALLED_APPS=[
        'django.contrib.contenttypes',
        'django.contrib.staticfiles',
    ],
    AFRICA_TALKING_USERNAME='your_username',  # Replace with your Africa's Talking username
    AFRICA_TALKING_API_KEY='your_api_key',    # Replace with your Africa's Talking API key
)

if __name__ == "__main__":
    execute_from_command_line(['manage.py', 'runserver'])
