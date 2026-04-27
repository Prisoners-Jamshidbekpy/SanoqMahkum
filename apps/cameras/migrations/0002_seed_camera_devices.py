from django.db import migrations

FAKE_CAMERA_IPS = (
    "192.168.88.230",
    "192.168.88.231",
    "192.168.88.232",
    "192.168.88.233",
    "192.168.88.237",
    "192.168.88.2",
    "192.168.88.4",
    "192.168.88.5",
)


def seed_camera_devices(apps, schema_editor):
    CameraDevice = apps.get_model("cameras", "CameraDevice")
    for index, ip_address in enumerate(FAKE_CAMERA_IPS, start=1):
        CameraDevice.objects.update_or_create(
            ipv4_address=ip_address,
            defaults={
                "name": f"Kamera {index}",
                "port": 80,
                "is_active": True,
                "is_simulated": True,
            },
        )


def remove_seeded_camera_devices(apps, schema_editor):
    CameraDevice = apps.get_model("cameras", "CameraDevice")
    CameraDevice.objects.filter(ipv4_address__in=FAKE_CAMERA_IPS).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("cameras", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_camera_devices, remove_seeded_camera_devices),
    ]
