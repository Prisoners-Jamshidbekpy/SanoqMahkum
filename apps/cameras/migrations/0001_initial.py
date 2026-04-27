import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("common", "0005_colony_addition_info_ru_colony_addition_info_uz_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="CameraDevice",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqti")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqti")),
                ("name", models.CharField(max_length=255, verbose_name="Kamera nomi")),
                ("ipv4_address", models.GenericIPAddressField(unique=True, verbose_name="IPv4 manzil")),
                ("ipv6_address", models.GenericIPAddressField(blank=True, null=True, verbose_name="IPv6 manzil")),
                ("mac_address", models.CharField(blank=True, max_length=17, null=True, verbose_name="MAC manzil")),
                ("port", models.PositiveIntegerField(default=80, verbose_name="Port")),
                ("username", models.CharField(blank=True, max_length=255, verbose_name="Login")),
                ("password", models.CharField(blank=True, max_length=255, verbose_name="Parol")),
                ("is_active", models.BooleanField(default=True, verbose_name="Faolmi")),
                ("is_simulated", models.BooleanField(default=True, verbose_name="Soxta generator uchunmi")),
                ("next_simulated_event_at", models.DateTimeField(blank=True, null=True, verbose_name="Keyingi soxta event vaqti")),
                (
                    "object",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.RESTRICT,
                        related_name="camera_devices",
                        to="common.object",
                        verbose_name="Obyekt",
                    ),
                ),
            ],
            options={
                "verbose_name": "Kamera qurilmasi",
                "verbose_name_plural": "Kamera qurilmalari",
                "ordering": ["ipv4_address", "name"],
            },
        ),
        migrations.CreateModel(
            name="HumanDetectionEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqti")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqti")),
                ("name", models.CharField(blank=True, default="Odam aniqlandi", max_length=255, null=True, verbose_name="Event nomi")),
                ("description", models.TextField(blank=True, null=True, verbose_name="Event tavsifi")),
                ("timestamp", models.DateTimeField(default=django.utils.timezone.now, verbose_name="Aniqlangan vaqt")),
                ("image", models.ImageField(blank=True, null=True, upload_to="detection_events/", verbose_name="Rasm")),
                ("event_type", models.CharField(default="motion", max_length=50, verbose_name="Event turi")),
                ("is_simulated", models.BooleanField(default=True, verbose_name="Soxta eventmi")),
                ("is_read", models.BooleanField(default=False, verbose_name="Mobil ko'rdimi")),
                ("notified_at", models.DateTimeField(blank=True, null=True, verbose_name="Mobilga yuborilgan vaqt")),
                (
                    "camera_device",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="detection_events",
                        to="cameras.cameradevice",
                        verbose_name="Kamera qurilmasi",
                    ),
                ),
            ],
            options={
                "verbose_name": "Odam aniqlash eventi",
                "verbose_name_plural": "Odam aniqlash eventlari",
                "ordering": ["-timestamp", "-id"],
            },
        ),
    ]
