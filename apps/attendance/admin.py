from typing import ClassVar

from django import forms
from django.contrib import admin, messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.common.admin_chained import ChainedLocationAdminMixin
from apps.common.admin_forms import limit_chained_field_queryset, set_chained_field_widget

from .models import (
    AttendanceObject,
    AttendanceObjectRecord,
    AttendanceObjectTimeSlot,
    AttendancePrisoner,
    AttendanceRecord,
    AttendenceTimeSlot,
    FaceIDDevice,
    FaceIDEvent,
)
from .services import assign_object_prisoners_from_placement, finalize_attendance_session


class CreatedUpdatedAdminMixin:
    readonly_fields = ("created_at", "updated_at")


class FaceIDDeviceAdminForm(forms.ModelForm):
    _chained_url_map: ClassVar[dict[str, dict[str, str]]] = {}

    class Meta:
        model = FaceIDDevice
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        limit_chained_field_queryset(
            self,
            field_name="colony",
            parent_field_name="region",
            related_lookup="province__region_id",
        )
        limit_chained_field_queryset(
            self,
            field_name="object",
            parent_field_name="colony",
            related_lookup="colony_id",
        )
        for field_name, config in self._chained_url_map.items():
            set_chained_field_widget(
                self,
                field_name=field_name,
                parent_field_name=config["parent"],
                url=config["url"],
            )


class AttendanceObjectAdminForm(forms.ModelForm):
    _chained_url_map: ClassVar[dict[str, dict[str, str]]] = {}

    class Meta:
        model = AttendanceObject
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        limit_chained_field_queryset(
            self,
            field_name="colony",
            parent_field_name="region",
            related_lookup="province__region_id",
        )
        limit_chained_field_queryset(
            self,
            field_name="object",
            parent_field_name="colony",
            related_lookup="colony_id",
        )
        for field_name, config in self._chained_url_map.items():
            set_chained_field_widget(
                self,
                field_name=field_name,
                parent_field_name=config["parent"],
                url=config["url"],
            )


@admin.register(FaceIDDevice)
class FaceIDDeviceAdmin(ChainedLocationAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    form = FaceIDDeviceAdminForm
    list_display = (
        "id",
        "device_name",
        "ipv4",
        "channel_id",
        "region",
        "colony",
        "object",
        "is_active",
        "is_online",
        "last_event_time",
    )
    list_filter = ("is_active", "is_online", "region", "colony", "object")
    search_fields = ("device_name", "ipv4", "device_id", "mac_address", "serial_number")
    readonly_fields = (
        *CreatedUpdatedAdminMixin.readonly_fields,
        "unique_key",
        "last_seen",
        "last_event_time",
    )


@admin.register(AttendenceTimeSlot)
class AttendenceTimeSlotAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "time_type", "start_time", "finish_time", "is_active")
    list_filter = ("time_type", "is_active")
    search_fields = ("time_type",)
    ordering = ("time_type", "start_time")


class AttendanceObjectTimeSlotInline(admin.TabularInline):
    model = AttendanceObjectTimeSlot
    extra = 0
    autocomplete_fields = ("time_slot",)


@admin.register(AttendanceObject)
class AttendanceObjectAdmin(ChainedLocationAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    form = AttendanceObjectAdminForm
    list_display = ("id", "name", "region", "colony", "object", "is_active")
    list_filter = ("is_active", "region", "colony")
    search_fields = ("name", "object__name", "region__name", "colony__name")
    inlines = (AttendanceObjectTimeSlotInline,)
    actions = ("assign_selected_object_prisoners",)

    @admin.action(
        description=_("Shu obyektga biriktirilgan mahkumlarni bugungi sanoqqa sinxronlash")
    )
    def assign_selected_object_prisoners(self, request, queryset):
        added_total = 0
        for attendance_object in queryset:
            added_total += assign_object_prisoners_from_placement(attendance_object)
        self.message_user(
            request,
            _("Qo'shilgan mahkum sanoqlari soni: %(count)s") % {"count": added_total},
            level=messages.SUCCESS,
        )


@admin.register(AttendanceObjectRecord)
class AttendanceObjectRecordAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "attendance_object",
        "date",
        "started_at",
        "finished_at",
        "status",
        "progress_text",
    )
    list_filter = ("status", "date", "attendance_object__region", "attendance_object__colony")
    search_fields = ("attendance_object__name", "attendance_object__object__name")
    autocomplete_fields = ("attendance_object", "time_slot")
    actions = ("finalize_selected_sessions",)

    @admin.action(description=_("Tanlangan yo'qlamalarni yakunlash"))
    def finalize_selected_sessions(self, request, queryset):
        finalized = 0
        now = timezone.now()
        for object_record in queryset:
            finalize_attendance_session(object_record, now=now, force=True)
            finalized += 1
        self.message_user(
            request,
            _("Yakunlangan yo'qlamalar soni: %(count)s") % {"count": finalized},
            level=messages.SUCCESS,
        )


@admin.register(AttendancePrisoner)
class AttendancePrisonerAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "prisoner", "attendance_object", "date", "status")
    list_filter = ("status", "date", "attendance_object__region", "attendance_object__colony")
    search_fields = ("prisoner__full_name", "prisoner__face_employee_no", "attendance_object__name")
    autocomplete_fields = ("prisoner", "attendance_object")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "prisoner",
        "attendance_object_record",
        "status",
        "timestamp",
    )
    list_filter = ("status", "attendance_object_record__date")
    search_fields = (
        "prisoner__full_name",
        "attendance_object_record__attendance_object__name",
        "note",
    )
    autocomplete_fields = ("attendance_object_record", "attendance_prisoner", "prisoner")
    readonly_fields = (*CreatedUpdatedAdminMixin.readonly_fields, "attendance_object")

    @admin.display(description=_("Yo'qlama obyekti"))
    def attendance_object(self, obj):
        return obj.attendance_object


@admin.register(FaceIDEvent)
class FaceIDEventAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "event_time", "employee_no", "person_name", "device")
    list_filter = ("event_type", "device")
    search_fields = ("employee_no", "person_name", "device__device_name", "device__ipv4")
    autocomplete_fields = ("device",)
    readonly_fields = (*CreatedUpdatedAdminMixin.readonly_fields, "raw_payload")
