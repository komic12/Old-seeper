from django.db import migrations


def match_real_vehicle_media(apps, schema_editor):
    Vehicle = apps.get_model("orders", "Vehicle")
    media = {
        "Toyota Fielder": "/static/cars/toyota-fielder.jpg",
        "Toyota Noah/Voxy": "/static/cars/toyota-noah.jpg",
        "Toyota Prado TX": "/static/cars/toyota-prado.jpg",
        "Land Cruiser V8": "/static/cars/toyota-land-cruiser-v8.jpg",
        "Van Hiace 14-seater": "/static/cars/toyota-hiace.jpg",
    }
    for vehicle in Vehicle.objects.using(schema_editor.connection.alias).all():
        if vehicle.name in media:
            vehicle.image_url = media[vehicle.name]
            vehicle.glb_url = ""
            vehicle.save(update_fields=["image_url", "glb_url"])


class Migration(migrations.Migration):
    dependencies = [("orders", "0006_alter_booking_status")]

    operations = [migrations.RunPython(match_real_vehicle_media, migrations.RunPython.noop)]
