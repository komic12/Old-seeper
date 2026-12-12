from django.db import migrations


VEHICLES = [
    (
        "Toyota Fielder",
        "sedan",
        5,
        4000,
        25000,
        "https://images.unsplash.com/photo-1605559424843-9e4c228bf1c2?w=600&h=400&fit=crop",
        "City errands, Uber",
    ),
    (
        "Toyota Noah/Voxy",
        "mpv",
        7,
        6500,
        40000,
        "https://images.unsplash.com/photo-1544620347-c4fd4a3d5957?w=600&h=400&fit=crop",
        "Family, Sori trips",
    ),
    (
        "Toyota Prado TX",
        "suv",
        7,
        12000,
        75000,
        "https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?w=600&h=400&fit=crop",
        "NGO, weddings, VIP",
    ),
    (
        "Land Cruiser V8",
        "suv",
        7,
        18000,
        115000,
        "https://images.unsplash.com/photo-1583121274602-3e2820c69888?w=600&h=400&fit=crop",
        "VIP, government, tours",
    ),
    (
        "Van Hiace 14-seater",
        "van",
        14,
        9000,
        58000,
        "https://images.unsplash.com/photo-1570125909517-53cb21c89ff2?w=600&h=400&fit=crop",
        "Groups, airport trips",
    ),
]


def seed_fleet(apps, schema_editor):
    Vehicle = apps.get_model("orders", "Vehicle")
    BusinessSettings = apps.get_model("orders", "BusinessSettings")
    for name, category, seats, daily, weekly, image, description in VEHICLES:
        Vehicle.objects.using(schema_editor.connection.alias).get_or_create(
            name=name,
            defaults={
                "category": category,
                "seats": seats,
                "daily_rate": daily,
                "weekly_rate": weekly,
                "image_url": image,
                "description": description,
                "is_available": True,
            },
        )
    BusinessSettings.objects.using(schema_editor.connection.alias).get_or_create(
        pk=1,
        defaults={
            "business_name": "Lakeside Car Hire Kisumu",
            "phone": "0111 528 563",
            "email": "lakesidecarhire.kisumu@gmail.com",
            "address": "Tom Mboya Estate, Near Tumaini Supermarket",
            "driver_fee_per_day": 2000,
            "manual_payment_instructions": "Payment is confirmed manually by Lakeside staff.",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("orders", "0001_initial")]

    operations = [migrations.RunPython(seed_fleet, migrations.RunPython.noop)]
