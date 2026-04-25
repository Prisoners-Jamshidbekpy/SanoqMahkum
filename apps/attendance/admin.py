from datetime import timedelta

from django.contrib import admin, messages
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .choices import AttendanceRecordStatus, AttendanceSessionStatus
from .models import (
    AttendanceDailySlot,
    AttendanceObject,
    AttendancePrisoner,
    AttendanceRecord,
    AttendanceTime,
    AttendanceTimeObject,
    AttendanceTimePrisoner,
    FaceIDDevice,
    FaceIDEvent,
)
from .services import assign_object_prisoners_from_placement, finalize_attendance_session

STALE_DEVICE_MINUTES = 15


class CreatedUpdatedAdminMixin:
    readonly_fields = ("created_at", "updated_at")


class ActiveWindowListFilter(admin.SimpleListFilter):
    title = _("Oyna holati")
    parameter_name = "window_state"

    def lookups(self, request, model_admin):
        return (
            ("open", _("Hozir faol")),
            ("upcoming", _("Kutilmoqda")),
            ("closed", _("Yopilgan")),
        )

    def queryset(self, request, queryset):
        now = timezone.now()
        value = self.value()
        if value == "open":
            return queryset.filter(starts_at__lte=now, ends_at__gt=now).exclude(
                status=AttendanceSessionStatus.CANCELED
            )
        if value == "upcoming":
            return queryset.filter(starts_at__gt=now)
        if value == "closed":
            return queryset.filter(Q(ends_at__lte=now) | Q(status=AttendanceSessionStatus.FINISHED))
        return queryset


class EventMatchStateListFilter(admin.SimpleListFilter):
    title = _("Bog'lanish holati")
    parameter_name = "match_state"

    def lookups(self, request, model_admin):
        return (
            ("with_session", _("Yo'qlama oynasi topilgan")),
            ("without_session", _("Oynaga tushmagan")),
            ("matched_prisoner", _("Mahkum bilan bog'langan")),
            ("unmatched_prisoner", _("Mahkum topilmagan")),
        )

    def queryset(self, request, queryset):
        value = self.value()
        if value == "with_session":
            return queryset.filter(attendance_time__isnull=False)
        if value == "without_session":
            return queryset.filter(attendance_time__isnull=True)
        if value == "matched_prisoner":
            return queryset.filter(prisoner__isnull=False)
        if value == "unmatched_prisoner":
            return queryset.filter(attendance_time__isnull=False, prisoner__isnull=True)
        return queryset


class AttendanceRecordSourceListFilter(admin.SimpleListFilter):
    title = _("Manbasi")
    parameter_name = "record_source"

    def lookups(self, request, model_admin):
        return (
            ("faceid", _("FaceID orqali")),
            ("missed", _("Kelmagan deb yopilgan")),
            ("manual_note", _("Izoh bilan yozilgan")),
        )

    def queryset(self, request, queryset):
        value = self.value()
        if value == "faceid":
            return queryset.filter(event__isnull=False)
        if value == "missed":
            return queryset.filter(status=AttendanceRecordStatus.MISSED, event__isnull=True)
        if value == "manual_note":
            return queryset.filter(note__isnull=False).exclude(note="")
        return queryset


class DeviceFreshnessListFilter(admin.SimpleListFilter):
    title = _("Qurilma holati")
    parameter_name = "device_freshness"

    def lookups(self, request, model_admin):
        return (
            ("recent", _("Yaqinda signal bergan")),
            ("stale", _("Ancha vaqtdan beri jim")),
            ("never_seen", _("Hali event kelmagan")),
        )

    def queryset(self, request, queryset):
        threshold = timezone.now() - timedelta(minutes=STALE_DEVICE_MINUTES)
        value = self.value()
        if value == "recent":
            return queryset.filter(last_seen__gte=threshold)
        if value == "stale":
            return queryset.filter(last_seen__lt=threshold)
        if value == "never_seen":
            return queryset.filter(last_seen__isnull=True)
        return queryset


class AttendanceTimeObjectInline(admin.TabularInline):
    model = AttendanceTimeObject
    extra = 0
    autocomplete_fields = ("attendance_object",)
    show_change_link = True


class AttendanceTimePrisonerInline(admin.TabularInline):
    model = AttendanceTimePrisoner
    extra = 0
    autocomplete_fields = ("attendance_prisoner",)
    show_change_link = True


class AttendanceDailySlotInline(admin.TabularInline):
    model = AttendanceDailySlot
    extra = 0
    fields = ("start_time", "duration_minutes", "time_type", "is_active")
    readonly_fields = ("time_type",)
    show_change_link = True


class AttendancePrisonerInline(admin.TabularInline):
    model = AttendancePrisoner
    extra = 0
    fields = ("prisoner", "face_employee_no_display", "status")
    autocomplete_fields = ("prisoner",)
    readonly_fields = ("face_employee_no_display",)
    show_change_link = True

    @admin.display(description=_("FaceID uchun mahkum raqami"))
    def face_employee_no_display(self, obj):
        if not obj or not obj.prisoner_id:
            return None
        return obj.prisoner.face_employee_no


@admin.register(FaceIDDevice)
class FaceIDDeviceAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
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
    list_filter = (
        "is_active",
        "is_online",
        DeviceFreshnessListFilter,
        "region",
        "colony",
        "object",
    )
    search_fields = (
        "device_name",
        "ipv4",
        "device_id",
        "mac_address",
        "unique_key",
        "serial_number",
    )
    list_select_related = ("region", "colony", "object")
    autocomplete_fields = ("region", "colony", "object")
    readonly_fields = (
        *CreatedUpdatedAdminMixin.readonly_fields,
        "unique_key",
        "last_seen",
        "last_event_time",
    )
    ordering = ("region", "colony", "object", "device_name")
    actions = ("activate_devices", "deactivate_devices")
    fieldsets = (
        (
            _("Asosiy"),
            {
                "fields": (
                    ("device_name", "device_type"),
                    ("region", "colony", "object"),
                    ("ipv4", "ipv6"),
                    ("port", "channel_id"),
                    ("device_id", "serial_number"),
                    ("mac_address", "unique_key"),
                )
            },
        ),
        (_("Ruxsatlar"), {"fields": (("username", "password"), ("is_active", "is_online"))}),
        (
            _("Tizim"),
            {
                "fields": (
                    "callback_url",
                    "last_seen",
                    "last_event_time",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    @admin.action(description=_("Tanlangan qurilmalarni faollashtirish"))
    def activate_devices(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(
            request,
            _("Faollashtirilgan qurilmalar soni: %(count)s") % {"count": updated},
            level=messages.SUCCESS,
        )

    @admin.action(description=_("Tanlangan qurilmalarni nofaol qilish"))
    def deactivate_devices(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(
            request,
            _("Nofaol qilingan qurilmalar soni: %(count)s") % {"count": updated},
            level=messages.WARNING,
        )


@admin.register(AttendanceTime)
class AttendanceTimeAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "slot",
        "occurrence_date",
        "starts_at",
        "window_end_display",
        "time_type",
        "status",
        "started_at",
        "finished_at",
    )
    list_filter = ("time_type", "status", ActiveWindowListFilter)
    search_fields = ("starts_at", "ends_at", "slot__attendance_object__object__name")
    date_hierarchy = "starts_at"
    ordering = ("-starts_at",)
    inlines = (AttendanceTimeObjectInline, AttendanceTimePrisonerInline)
    readonly_fields = (
        *CreatedUpdatedAdminMixin.readonly_fields,
        "occurrence_date",
        "started_at",
        "finished_at",
    )
    actions = ("sync_selected_statuses", "finalize_selected_sessions")
    fieldsets = (
        (
            _("Asosiy"),
            {
                "fields": (
                    "slot",
                    ("occurrence_date", "status"),
                    ("starts_at", "ends_at"),
                    ("duration_minutes", "time_type"),
                )
            },
        ),
        (_("Tizim"), {"fields": ("started_at", "finished_at", "created_at", "updated_at")}),
    )

    @admin.display(description=_("Tugash vaqti"))
    def window_end_display(self, obj):
        return obj.window_end

    @admin.action(description=_("Tanlangan yo'qlama oynalari statusini sinxronlash"))
    def sync_selected_statuses(self, request, queryset):
        now = timezone.now()
        changed = 0
        for session in queryset:
            previous = (session.status, session.started_at, session.finished_at)
            session.sync_status(now=now)
            current = (session.status, session.started_at, session.finished_at)
            if current != previous:
                session.save(
                    update_fields=["status", "started_at", "finished_at", "ends_at", "updated_at"]
                )
                changed += 1

        self.message_user(
            request,
            _("Yangilangan attendance oynalari soni: %(count)s") % {"count": changed},
            level=messages.SUCCESS,
        )

    @admin.action(description=_("Tanlangan yo'qlama oynalarini yakunlash va kelmaganlarni yozish"))
    def finalize_selected_sessions(self, request, queryset):
        now = timezone.now()
        finalized = 0
        missed_records = 0
        for session in queryset:
            missed_records += finalize_attendance_session(session, now=now, force=True)
            finalized += 1

        self.message_user(
            request,
            _("Yakunlangan oynalar: %(sessions)s. Yaratilgan kelmagan natijalar: %(records)s")
            % {"sessions": finalized, "records": missed_records},
            level=messages.SUCCESS,
        )


@admin.register(AttendanceObject)
class AttendanceObjectAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    change_form_template = "admin/attendance/attendanceobject/change_form.html"
    list_display = ("id", "object", "region", "colony", "status", "assigned_prisoners_count")
    list_filter = ("status", "region", "colony")
    search_fields = ("object__name", "region__name", "colony__name")
    list_select_related = ("region", "colony", "object")
    autocomplete_fields = ("region", "colony", "object")
    ordering = ("region", "colony", "object")
    inlines = (AttendanceDailySlotInline, AttendancePrisonerInline)
    actions = ("assign_selected_object_prisoners",)
    fieldsets = (
        (_("Joylashuv va obyektlar"), {"fields": (("region", "colony"), "object", "status")}),
        (_("Tizim"), {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description=_("Mahkumlar"))
    def assigned_prisoners_count(self, obj):
        return obj.attendance_prisoners.count()

    @admin.action(description=_("Shu obyektga biriktirilgan barcha mahkumlarni qo'shish"))
    def assign_selected_object_prisoners(self, request, queryset):
        added_total = 0
        for attendance_object in queryset:
            added_total += assign_object_prisoners_from_placement(attendance_object)
        self.message_user(
            request,
            _("Qo'shilgan mahkum yo'qlamalari soni: %(count)s") % {"count": added_total},
            level=messages.SUCCESS,
        )

    def response_change(self, request, obj):
        if "_assign_object_prisoners" in request.POST:
            added_count = assign_object_prisoners_from_placement(obj)
            self.message_user(
                request,
                _("Qo'shilgan mahkum yo'qlamalari soni: %(count)s") % {"count": added_count},
                level=messages.SUCCESS,
            )
            return HttpResponseRedirect(".")
        return super().response_change(request, obj)


@admin.register(AttendancePrisoner)
class AttendancePrisonerAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "prisoner",
        "attendance_object",
        "face_employee_no_display",
        "status",
        "linked_sessions_count",
    )
    list_filter = (
        "status",
        "attendance_object__region",
        "attendance_object__colony",
        "attendance_object",
    )
    search_fields = (
        "prisoner__full_name",
        "prisoner__face_employee_no",
        "attendance_object__object__name",
    )
    autocomplete_fields = ("prisoner", "attendance_object")
    list_select_related = (
        "prisoner",
        "attendance_object",
        "attendance_object__region",
        "attendance_object__colony",
    )
    ordering = ("attendance_object", "prisoner")
    fieldsets = (
        (
            _("Asosiy"),
            {"fields": ("prisoner", "attendance_object", "face_employee_no_display", "status")},
        ),
        (_("Tizim"), {"fields": ("created_at", "updated_at")}),
    )

    readonly_fields = (*CreatedUpdatedAdminMixin.readonly_fields, "face_employee_no_display")

    @admin.display(description=_("Yo'qlama vaqtlari"))
    def linked_sessions_count(self, obj):
        return obj.attendance_times.count()

    @admin.display(description=_("FaceID uchun mahkum raqami"))
    def face_employee_no_display(self, obj):
        return obj.prisoner.face_employee_no


@admin.register(FaceIDEvent)
class FaceIDEventAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "event_time",
        "employee_no",
        "person_name",
        "device",
        "attendance_time",
        "processing_status",
        "is_successful",
    )
    list_filter = (
        "processing_status",
        EventMatchStateListFilter,
        "event_type",
        "is_successful",
        "is_face_event",
        "device",
    )
    search_fields = (
        "employee_no",
        "person_name",
        "device__device_name",
        "device__ipv4",
        "serial_no",
    )
    autocomplete_fields = ("device", "attendance_time", "prisoner", "attendance_prisoner")
    list_select_related = ("device", "attendance_time", "prisoner", "attendance_prisoner")
    readonly_fields = (*CreatedUpdatedAdminMixin.readonly_fields, "raw_payload")
    date_hierarchy = "event_time"
    ordering = ("-event_time", "-id")
    fieldsets = (
        (
            _("Asosiy"),
            {
                "fields": (
                    ("event_time", "device"),
                    ("attendance_time", "attendance_prisoner"),
                    ("prisoner", "employee_no"),
                    ("person_name", "processing_status"),
                    ("is_face_event", "is_successful"),
                )
            },
        ),
        (
            _("Tizim"),
            {
                "fields": (
                    ("event_type", "event_state"),
                    ("major_event_type", "sub_event_type"),
                    ("serial_no", "verify_no"),
                    "current_verify_mode",
                    "attendance_status",
                    "processing_note",
                    "raw_payload",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "recorded_at",
        "prisoner",
        "attendance_time",
        "attendance_object",
        "status",
        "device",
    )
    list_filter = (
        "status",
        AttendanceRecordSourceListFilter,
        "attendance_time",
        "attendance_object",
    )
    search_fields = ("prisoner__full_name", "attendance_object__object__name", "note")
    autocomplete_fields = (
        "attendance_time",
        "attendance_object",
        "attendance_prisoner",
        "prisoner",
        "device",
        "event",
    )
    list_select_related = (
        "attendance_time",
        "attendance_object",
        "attendance_prisoner",
        "prisoner",
        "device",
        "event",
    )
    date_hierarchy = "recorded_at"
    ordering = ("-recorded_at", "-id")
    fieldsets = (
        (
            _("Asosiy"),
            {
                "fields": (
                    ("attendance_time", "attendance_object"),
                    ("attendance_prisoner", "prisoner"),
                    ("status", "recorded_at"),
                    ("device", "event"),
                    "note",
                )
            },
        ),
        (_("Tizim"), {"fields": ("created_at", "updated_at")}),
    )


@admin.register(AttendanceTimeObject)
class AttendanceTimeObjectAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "attendance_time", "attendance_object", "created_at")
    autocomplete_fields = ("attendance_time", "attendance_object")
    list_select_related = ("attendance_time", "attendance_object")
    search_fields = ("attendance_object__object__name",)


@admin.register(AttendanceTimePrisoner)
class AttendanceTimePrisonerAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "attendance_time", "attendance_prisoner", "created_at")
    autocomplete_fields = ("attendance_time", "attendance_prisoner")
    list_select_related = (
        "attendance_time",
        "attendance_prisoner",
        "attendance_prisoner__prisoner",
    )
    search_fields = (
        "attendance_prisoner__prisoner__full_name",
        "attendance_prisoner__prisoner__face_employee_no",
    )


@admin.register(AttendanceDailySlot)
class AttendanceDailySlotAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "attendance_object",
        "start_time",
        "duration_minutes",
        "time_type",
        "is_active",
    )
    list_filter = (
        "is_active",
        "time_type",
        "attendance_object__region",
        "attendance_object__colony",
    )
    search_fields = (
        "attendance_object__object__name",
        "attendance_object__colony__name",
        "attendance_object__region__name",
    )
    autocomplete_fields = ("attendance_object",)
    list_select_related = (
        "attendance_object",
        "attendance_object__region",
        "attendance_object__colony",
        "attendance_object__object",
    )
    ordering = ("attendance_object", "start_time")
    readonly_fields = (*CreatedUpdatedAdminMixin.readonly_fields, "time_type")
    fieldsets = (
        (
            _("Asosiy"),
            {
                "fields": (
                    "attendance_object",
                    ("start_time", "duration_minutes"),
                    ("time_type", "is_active"),
                )
            },
        ),
        (_("Tizim"), {"fields": ("created_at", "updated_at")}),
    )
