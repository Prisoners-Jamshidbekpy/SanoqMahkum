from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from apps.employes.admin_role_scope import RoleScopedAdminMixin

from .models import CameraDevice, HumanDetectionEvent
from .services import (
    is_fake_detection_generator_enabled,
    set_fake_detection_generator_enabled,
)


@admin.register(CameraDevice)
class CameraDeviceAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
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
class HumanDetectionEventAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    change_list_template = "admin/cameras/humandetectionevent/change_list.html"
    ordering = ("-id",)
    list_display = (
        "id",
        "name",
        "image_preview",
        "camera_device",
        "event_type",
        "timestamp",
        "is_simulated",
        "is_read",
        "notified_at",
        # "generator_state",
    )
    list_filter = ("event_type", "is_simulated", "is_read")
    search_fields = (
        "name",
        "description",
        "camera_device__name",
        "camera_device__ipv4_address",
    )
    readonly_fields = ("image_preview_large",)
    fields = (
        "name",
        "description",
        "camera_device",
        "timestamp",
        "event_type",
        "is_simulated",
        "is_read",
        "notified_at",
        "image",
        "image_preview_large",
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
        extra_context["generator_status_label"] = _("Yoqilgan") if enabled else _("O'chirilgan")
        extra_context["generator_toggle_url"] = reverse(
            "admin:cameras_humandetectionevent_toggle_generator"
        )
        return super().changelist_view(request, extra_context=extra_context)

    def toggle_generator_view(self, request):
        enabled = not is_fake_detection_generator_enabled()
        set_fake_detection_generator_enabled(enabled)
        message = _("Motion  yoqildi.") if enabled else _("Motion to'xtatildi.")
        self.message_user(request, message, level=messages.SUCCESS)
        return redirect("admin:cameras_humandetectionevent_changelist")

    @admin.display(description=_("Rasm"))
    def image_preview(self, obj):
        if not obj.image:
            return "—"
        preview_style = "height:48px; width:72px; object-fit:cover; border-radius:6px;"
        return format_html(
            '<a href="{url}" target="_blank" rel="noopener noreferrer">'
            '<img src="{url}" alt="{name}" style="{style}" />'
            "</a>",
            url=obj.image.url,
            name=obj.name or "event-image",
            style=preview_style,
        )

    @admin.display(description=_("Rasm preview"))
    def image_preview_large(self, obj):
        if not obj or not obj.image:
            return "—"
        preview_style = "max-height:320px; max-width:100%; border-radius:8px;"
        return format_html(
            '<a href="{url}" target="_blank" rel="noopener noreferrer">'
            '<img src="{url}" alt="{name}" style="{style}" />'
            "</a>",
            url=obj.image.url,
            name=obj.name or "event-image",
            style=preview_style,
        )
