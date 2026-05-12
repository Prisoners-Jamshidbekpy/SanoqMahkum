from django.contrib import admin, messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.common.autocomplete.forms import (
    AttendanceObjectAutocompleteForm,
    FaceIDDeviceAutocompleteForm,
)
from apps.employes.admin_role_scope import RoleScopedAdminMixin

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


@admin.register(FaceIDDevice)
class FaceIDDeviceAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    form = FaceIDDeviceAutocompleteForm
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
class AttendenceTimeSlotAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "time_type",
        "start_time",
        "finish_time",
        "is_active",
        "emergency_check",
        "requirement_check",
    )
    list_filter = ("time_type", "is_active", "emergency_check", "requirement_check")
    search_fields = ("time_type", "start_time", "finish_time")
    ordering = ("time_type", "start_time")


class AttendanceObjectTimeSlotInline(RoleScopedAdminMixin, admin.TabularInline):
    model = AttendanceObjectTimeSlot
    extra = 0
    autocomplete_fields = ("time_slot",)


@admin.register(AttendanceObject)
class AttendanceObjectAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    form = AttendanceObjectAutocompleteForm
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
class AttendanceObjectRecordAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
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
class AttendancePrisonerAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "prisoner", "attendance_object", "date", "status")
    list_filter = ("status", "date", "attendance_object__region", "attendance_object__colony")
    search_fields = ("prisoner__full_name", "prisoner__face_employee_no", "attendance_object__name")
    autocomplete_fields = ("prisoner", "attendance_object")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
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
class FaceIDEventAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "event_time", "employee_no", "person_name", "device")
    list_filter = ("event_type", "device")
    search_fields = ("employee_no", "person_name", "device__device_name", "device__ipv4")
    autocomplete_fields = ("device",)
    readonly_fields = (*CreatedUpdatedAdminMixin.readonly_fields, "raw_payload")
