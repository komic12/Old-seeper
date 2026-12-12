# Lakeside Car Hire ordering system

This repository now runs the **Lakeside car-hire** storefront as a Django application. The original fleet, Kisumu branding, booking form, rate card, and pickup choices are retained; vehicle listings and booking submissions are now backed by the database rather than WhatsApp-only messages.

The public and customer interface is now React (Vite). Django remains the backend for authentication, database relationships, bookings, notifications, staff authorization, migrations, and APIs. The React bundle is built into `static/react/` and is served by Django in production.

The fleet uses real vehicle-family names and local photographic assets for Toyota Fielder, Toyota Noah/Voxy, Toyota Prado, Land Cruiser V8, and Toyota Hiace. Vehicle GLB assignments are intentionally blank until matching, verified GLB models are sourced; no unrelated 3D model is attached to a Toyota.

The other original files, `new.html` (KINGPRESS services) and `Idh.py` (a placeholder USSD prototype), remain separate and are not connected to this application.

## Architecture

- Django 5.2 serves the existing `car.html` storefront and same-origin JSON endpoints.
- Django sessions, password hashing, CSRF middleware, ORM validation, and staff authorization protect customer and staff actions.
- SQLite is the local default. PostgreSQL can be selected using environment variables.
- Database migrations create the schema and seed the five vehicles from the original fleet.
- Customers register as customers only. Staff accounts are created privately with Django's `createsuperuser` command or through the protected Django admin.
- Payments are recorded as unpaid until staff verify cash or another manual payment. No M-Pesa credentials, checkout, or automated payment confirmation are configured.

## Local setup (Windows PowerShell)

Use Python 3.10 or later.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Install and build the React frontend:

```powershell
npm install
npm run build
```

Edit `.env` and replace the example `SECRET_KEY`. Generate one with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Then initialize the database, create the first staff administrator, and run the local server:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/` for the storefront. The staff dashboard is at `http://127.0.0.1:8000/staff/`; fleet, customer, account, and business settings are managed at `http://127.0.0.1:8000/admin/`.

The included `.env.example` is only a template. `.env`, the SQLite database, and Python environment directories are excluded from version control.

## Configuration

Environment values are loaded from `.env` when present; process environment values also work.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Required Django signing key. Keep private and unique per environment. |
| `DEBUG` | `True` for local development; set `False` in deployment. |
| `ALLOWED_HOSTS` | Comma-separated hostnames accepted by Django. |
| `DB_ENGINE` | `sqlite` (default) or `postgresql`. |
| `DB_NAME` | SQLite filename for local use, or PostgreSQL database name. |
| `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection configuration. |
| `CSRF_TRUSTED_ORIGINS` | Optional comma-separated HTTPS origins when deployed behind a domain. |

For PostgreSQL, set `DB_ENGINE=postgresql` and provide the database connection values; `psycopg` is included in `requirements.txt`. Keep database credentials and `.env` outside source control.

## Customer and staff workflow

1. A customer registers or signs in from the storefront account dialog.
2. Available fleet data and current rates load from `/api/cars/`; search and vehicle type filters query the server.
3. An authenticated customer selects a vehicle, rental dates, driver option, and pickup details. The server validates the dates, availability, and authoritative price before saving.
4. Each request requires an idempotency key. Repeated submissions return the existing booking rather than creating duplicate orders.
5. Customers view their bookings, statuses, and in-app notifications in their account. They may cancel pending requests; other customers' booking IDs return not found.
6. Authorized staff use `/staff/` to search/filter bookings, update workflow and manually verified payment states, and print a receipt. The Django admin manages vehicles/prices, account activation, customer profiles, staff permissions, and business settings.

Booking states are Pending, Confirmed, Processing, Ready, Completed, and Cancelled. Payments remain Unpaid until a staff member explicitly records manual confirmation. A receipt is a booking record, not proof of payment.

## Database and tests

```powershell
python manage.py migrate
python manage.py check
python manage.py test orders.tests
```

Migrations are in `orders/migrations/`. The focused test suite covers registration/password hashing, CSRF, booking and price snapshots, duplicate submissions, date validation, vehicle conflicts, cross-customer access, the full staff status/payment workflow, notifications, and database failure responses.

## Deployment notes

`runserver` is for local development only. For a public deployment, use PostgreSQL, `DEBUG=False`, a unique secret, restricted `ALLOWED_HOSTS`, HTTPS, a production WSGI/ASGI server, and a correctly configured reverse proxy and static-file server. Back up the database and establish operational monitoring before accepting real bookings. M-Pesa Daraja is intentionally only an integration seam: add server-side credentials, a verified callback flow, and reconciliation before enabling online payments.
