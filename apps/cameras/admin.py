from django.contrib import admin

from .models import CameraDevice, HumanDetectionEvent


@admin.register(CameraDevice)
class CameraDeviceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "ipv4_address",
        "object",
        "is_active",
        "is_simulated",
        "next_simulated_event_at",
    )
    list_filter = ("is_active", "is_simulated")
    search_fields = ("name", "ipv4_address", "mac_address", "object__name")


@admin.register(HumanDetectionEvent)
class HumanDetectionEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "camera_device",
        "event_type",
        "timestamp",
        "is_simulated",
        "is_read",
        "notified_at",
    )
    list_filter = ("event_type", "is_simulated", "is_read")
    search_fields = ("name", "description", "camera_device__name", "camera_device__ipv4_address")
