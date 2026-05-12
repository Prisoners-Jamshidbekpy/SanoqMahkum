from typing import ClassVar

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.base.models import BaseModel
from apps.common.models import Object

from .image_utils import human_detection_event_image_upload_to, uploaded_file_to_jpeg_content


class CameraDevice(BaseModel):
    object = models.ForeignKey(
        Object,
        on_delete=models.RESTRICT,
        related_name="camera_devices",
        verbose_name=_("Obyekt"),
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=255, verbose_name=_("Kamera nomi"))
    ipv4_address = models.GenericIPAddressField(unique=True, verbose_name=_("IPv4 manzil"))
    ipv6_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name=_("IPv6 manzil"),
    )
    mac_address = models.CharField(
        max_length=17,
        null=True,
        blank=True,
        verbose_name=_("MAC manzil"),
    )
    port = models.PositiveIntegerField(default=80, verbose_name=_("Port"))
    username = models.CharField(max_length=255, blank=True, verbose_name=_("Login"))
    password = models.CharField(max_length=255, blank=True, verbose_name=_("Parol"))
    is_active = models.BooleanField(default=True, verbose_name=_("Faolmi"))
    is_simulated = models.BooleanField(default=True, verbose_name=_("eventmi"))
    next_simulated_event_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("event vaqti"),
    )

    class Meta:
        verbose_name = _("Kamera qurilmasi")
        verbose_name_plural = _("Kamera qurilmalari")
        ordering: ClassVar[list[str]] = ["ipv4_address", "name"]

    def __str__(self):
        return f"{self.name} ({self.ipv4_address})"


class HumanDetectionEvent(BaseModel):
    name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        default=_("Odam aniqlandi"),
        verbose_name=_("Event nomi"),
    )
    description = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("Event tavsifi"),
    )
    camera_device = models.ForeignKey(
        CameraDevice,
        on_delete=models.SET_NULL,
        related_name="detection_events",
        verbose_name=_("Kamera qurilmasi"),
        null=True,
        blank=True,
    )
    timestamp = models.DateTimeField(default=timezone.now, verbose_name=_("Aniqlangan vaqt"))
    image = models.ImageField(
        upload_to=human_detection_event_image_upload_to,
        null=True,
        blank=True,
        verbose_name=_("Rasm"),
    )
    event_type = models.CharField(
        max_length=50,
        default="motion",
        verbose_name=_("Event turi"),
    )
    is_simulated = models.BooleanField(default=True, verbose_name=_("eventmi"))
    is_read = models.BooleanField(default=False, verbose_name=_("Mobil ko'rdimi"))
    notified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Mobilga yuborilgan vaqt"),
    )

    class Meta:
        verbose_name = _("Odam aniqlash eventi")
        verbose_name_plural = _("Odam aniqlash eventlari")
        ordering: ClassVar[list[str]] = ["-timestamp", "-id"]

    def save(self, *args, **kwargs):
        if self.image and getattr(self.image, "_committed", True) is False:
            self.image = uploaded_file_to_jpeg_content(self.image)
        super().save(*args, **kwargs)

    def __str__(self):
        camera_name = self.camera_device.name if self.camera_device_id else _("Noma'lum kamera")
        return f"{camera_name} - {self.timestamp:%Y-%m-%d %H:%M:%S}"
