from django.db import migrations


def enrich_vehicles(apps, schema_editor):
    Vehicle = apps.get_model("orders", "Vehicle")
    specs = {
        "Toyota Fielder": ("Toyota", "Fielder", "Automatic", "Petrol"),
        "Toyota Noah/Voxy": ("Toyota", "Noah/Voxy", "Automatic", "Petrol"),
        "Toyota Prado TX": ("Toyota", "Prado TX", "Automatic", "Diesel"),
        "Land Cruiser V8": ("Toyota", "Land Cruiser V8", "Automatic", "Diesel"),
        "Van Hiace 14-seater": ("Toyota", "Hiace", "Manual", "Diesel"),
    }
    for vehicle in Vehicle.objects.using(schema_editor.connection.alias).all():
        manufacturer, model_name, transmission, fuel_type = specs.get(
            vehicle.name, ("Toyota", vehicle.name, "Automatic", "Petrol")
        )
        vehicle.manufacturer = manufacturer
        vehicle.model_name = model_name
        vehicle.transmission = transmission
        vehicle.fuel_type = fuel_type
        vehicle.glb_url = "/static/models/ferrari.glb"
        vehicle.save(
            update_fields=[
                "manufacturer",
                "model_name",
                "transmission",
                "fuel_type",
                "glb_url",
            ]
        )


class Migration(migrations.Migration):
    dependencies = [("orders", "0004_booking_dropoff_location_vehicle_fuel_type_and_more")]

    operations = [migrations.RunPython(enrich_vehicles, migrations.RunPython.noop)]
