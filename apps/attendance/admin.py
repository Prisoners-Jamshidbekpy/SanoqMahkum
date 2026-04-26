from django import forms
from django.contrib import admin, messages
from django.http import JsonResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.common.admin_forms import limit_chained_field_queryset
from apps.common.models import Colony, Object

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


class AttendanceChainedSelectAdminMixin:
    @staticmethod
    def _build_option_items(queryset):
        return [{"id": item.pk, "label": str(item)} for item in queryset]

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "load-colonies/",
                self.admin_site.admin_view(self.load_colonies_view),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_load_colonies",
            ),
            path(
                "load-objects/",
                self.admin_site.admin_view(self.load_objects_view),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_load_objects",
            ),
        ]
        return custom_urls + urls

    def load_colonies_view(self, request):
        region_id = request.GET.get("region")
        queryset = Colony.objects.none()
        if region_id:
            queryset = Colony.objects.filter(province__region_id=region_id).order_by("id")
        return JsonResponse({"results": self._build_option_items(queryset)})

    def load_objects_view(self, request):
        colony_id = request.GET.get("colony")
        queryset = Object.objects.none()
        if colony_id:
            queryset = Object.objects.filter(colony_id=colony_id).order_by("id")
        return JsonResponse({"results": self._build_option_items(queryset)})


class FaceIDDeviceAdminForm(forms.ModelForm):
    class Meta:
        model = FaceIDDevice
        fields = "__all__"

    class Media:
        js = ("attendance/admin_chained_selects.js",)

    def __init__(self, *args, colony_url=None, object_url=None, **kwargs):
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
        self.fields["colony"].widget = forms.Select(
            attrs={"data-chained-url": colony_url or "", "data-parent-field": "region"}
        )
        self.fields["object"].widget = forms.Select(
            attrs={"data-chained-url": object_url or "", "data-parent-field": "colony"}
        )


class AttendanceObjectAdminForm(forms.ModelForm):
    class Meta:
        model = AttendanceObject
        fields = "__all__"

    class Media:
        js = ("attendance/admin_chained_selects.js",)

    def __init__(self, *args, colony_url=None, object_url=None, **kwargs):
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
        self.fields["colony"].widget = forms.Select(
            attrs={"data-chained-url": colony_url or "", "data-parent-field": "region"}
        )
        self.fields["object"].widget = forms.Select(
            attrs={"data-chained-url": object_url or "", "data-parent-field": "colony"}
        )


@admin.register(FaceIDDevice)
class FaceIDDeviceAdmin(
    AttendanceChainedSelectAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin
):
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

    def get_form(self, request, obj=None, change=False, **kwargs):
        base_form = super().get_form(request, obj, change=change, **kwargs)
        colony_url = reverse("admin:attendance_faceiddevice_load_colonies")
        object_url = reverse("admin:attendance_faceiddevice_load_objects")

        class BoundFaceIDDeviceAdminForm(base_form):
            def __init__(self, *args, **inner_kwargs):
                inner_kwargs.setdefault("colony_url", colony_url)
                inner_kwargs.setdefault("object_url", object_url)
                super().__init__(*args, **inner_kwargs)

        return BoundFaceIDDeviceAdminForm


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
class AttendanceObjectAdmin(
    AttendanceChainedSelectAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin
):
    list_display = ("id", "name", "region", "colony", "object", "is_active")
    list_filter = ("is_active", "region", "colony")
    search_fields = ("name", "object__name", "region__name", "colony__name")
    inlines = (AttendanceObjectTimeSlotInline,)
    actions = ("assign_selected_object_prisoners",)

    def get_form(self, request, obj=None, change=False, **kwargs):
        base_form = super().get_form(request, obj, change=change, **kwargs)
        colony_url = reverse("admin:attendance_attendanceobject_load_colonies")
        object_url = reverse("admin:attendance_attendanceobject_load_objects")

        class BoundAttendanceObjectAdminForm(base_form):
            def __init__(self, *args, **inner_kwargs):
                inner_kwargs.setdefault("colony_url", colony_url)
                inner_kwargs.setdefault("object_url", object_url)
                super().__init__(*args, **inner_kwargs)

        return BoundAttendanceObjectAdminForm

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
