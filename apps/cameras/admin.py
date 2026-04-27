from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import CameraDevice, HumanDetectionEvent
from .services import is_fake_detection_generator_enabled, set_fake_detection_generator_enabled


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
    change_list_template = "admin/cameras/humandetectionevent/change_list.html"
    list_display = (
        "id",
        "name",
        "camera_device",
        "event_type",
        "timestamp",
        "is_simulated",
        "is_read",
        "notified_at",
        # "generator_state",
    )
    list_filter = ("event_type", "is_simulated", "is_read")
    search_fields = ("name", "description", "camera_device__name", "camera_device__ipv4_address")

    @admin.display(description=_("Generator holati"))
    def generator_state(self, _obj):
        enabled = is_fake_detection_generator_enabled()
        label = _("Yoqilgan") if enabled else _("O'chirilgan")
        color = "#28a745" if enabled else "#dc3545"
        return format_html(
            '<span style="font-weight:600;color:{};">{}</span>',
            color,
            label,
        )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "toggle-generator/",
                self.admin_site.admin_view(self.toggle_generator_view),
                name="cameras_humandetectionevent_toggle_generator",
            )
        ]
        return custom_urls + urls

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        enabled = is_fake_detection_generator_enabled()
        extra_context["generator_enabled"] = enabled
        extra_context["generator_toggle_url"] = reverse(
            "admin:cameras_humandetectionevent_toggle_generator"
        )
        return super().changelist_view(request, extra_context=extra_context)

    def toggle_generator_view(self, request):
        enabled = not is_fake_detection_generator_enabled()
        set_fake_detection_generator_enabled(enabled)
        message = (
            _("Soxta motion generator yoqildi.")
            if enabled
            else _("Soxta motion generator to'xtatildi.")
        )
        self.message_user(request, message, level=messages.SUCCESS)
        return redirect("admin:cameras_humandetectionevent_changelist")
