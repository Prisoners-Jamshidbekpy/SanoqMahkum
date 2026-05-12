import json
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _

from apps.prisoners.models import Prisoner

from .choices import AttendanceRecordStatus, AttendanceSessionStatus
from .models import (
    AttendanceObject,
    AttendanceObjectRecord,
    AttendancePrisoner,
    AttendanceRecord,
    AttendenceTimeSlot,
    FaceIDDevice,
    FaceIDEvent,
)

SUCCESS_FACE_SUB_EVENT_TYPES = {75, 76}
ACTIVE_TIME_SLOT_PREFETCH = Prefetch(
    "attendance_times_slots",
    queryset=AttendenceTimeSlot.objects.filter(is_active=True).order_by("time_type", "start_time"),
    to_attr="active_attendance_times_slots",
)


@dataclass
class ExtractedEvent:
    event_time: object
    event_type: str | None
    event_state: str | None
    major_event_type: int | None
    sub_event_type: int | None
    serial_no: int | None
    verify_no: int | None
    employee_no: str | None
    person_name: str | None
    current_verify_mode: str | None
    attendance_status: str | None
    status_value: int | None
    ip_address: str | None
    mac_address: str | None
    channel_id: int | None
    event_device_id: str | None


def normalize_payload(payload):
    if isinstance(payload, str):
        return json.loads(payload)
    return payload


def extract_request_payload(request):
    event_log = request.data.get("event_log")
    if event_log:
        return normalize_payload(event_log)

    if isinstance(request.data, dict) and request.data:
        return request.data

    body = request.body.decode("utf-8", errors="ignore").strip()
    if not body:
        raise ValueError("Empty request body")
    return normalize_payload(body)


def parse_event_time(value):
    if not value:
        return timezone.now()

    parsed = parse_datetime(value)
    if parsed is None:
        return timezone.now()
    if timezone.is_naive(parsed):
        return timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def to_local_date(value=None):
    value = value or timezone.now()
    if timezone.is_naive(value):
        value = timezone.make_aware(value, timezone.get_current_timezone())
    return timezone.localtime(value).date()


def get_sync_window_dates(now=None):
    now = now or timezone.now()
    local_today = to_local_date(now)
    return tuple(local_today + timedelta(days=offset) for offset in (-1, 0, 1))


def get_session_display_status(session, *, now=None):
    now = now or timezone.now()
    if now < session.started_at:
        return AttendanceSessionStatus.SCHEDULED
    if now < session.finished_at:
        return AttendanceSessionStatus.ACTIVE
    return AttendanceSessionStatus.FINISHED


def build_occurrence_start(slot, target_date):
    return timezone.make_aware(
        datetime.combine(target_date, slot.start_time),
        timezone.get_current_timezone(),
    )


def build_occurrence_finish(slot, target_date):
    return build_occurrence_start(slot, target_date) + slot.during_time


def extract_event_fields(payload):
    event_data = payload.get("AccessControllerEvent") or {}

    return ExtractedEvent(
        event_time=parse_event_time(payload.get("dateTime")),
        event_type=payload.get("eventType"),
        event_state=payload.get("eventState"),
        major_event_type=event_data.get("majorEventType"),
        sub_event_type=event_data.get("subEventType"),
        serial_no=event_data.get("serialNo"),
        verify_no=event_data.get("verifyNo"),
        employee_no=event_data.get("employeeNoString") or event_data.get("employeeNo"),
        person_name=event_data.get("name"),
        current_verify_mode=event_data.get("currentVerifyMode"),
        attendance_status=event_data.get("attendanceStatus"),
        status_value=event_data.get("statusValue"),
        ip_address=payload.get("ipAddress"),
        mac_address=payload.get("macAddress"),
        channel_id=payload.get("channelID") or 1,
        event_device_id=payload.get("deviceID"),
    )


def is_successful_face_event(payload):
    details = extract_event_fields(payload)

    if details.event_type != "AccessControllerEvent":
        return False, _("AccessControllerEvent emas")
    if details.event_state and details.event_state != "active":
        return False, _("Event active emas")
    if details.major_event_type is not None and details.major_event_type != 5:
        return False, _("Access control success major event emas")

    verify_mode = (details.current_verify_mode or "").lower()
    is_face_mode = "face" in verify_mode or details.sub_event_type in SUCCESS_FACE_SUB_EVENT_TYPES
    if not is_face_mode:
        return False, _("Face orqali muvaffaqiyatli o'tish emas")
    if "invalid" in verify_mode:
        return False, _("Tasdiqlash rejimi noto'g'ri")
    if details.status_value not in (None, 0, 1):
        return False, _("Status qiymati qo'llab-quvvatlanmadi")
    return True, ""


def resolve_device(payload):
    ipv4 = payload.get("ipAddress")
    channel_id = payload.get("channelID") or 1
    mac_address = payload.get("macAddress")
    device_id = payload.get("deviceID")

    if mac_address:
        device = FaceIDDevice.objects.filter(mac_address__iexact=mac_address).first()
        if device:
            return device

    if device_id:
        device = FaceIDDevice.objects.filter(device_id=device_id).first()
        if device:
            return device

    if ipv4:
        return FaceIDDevice.objects.filter(ipv4=ipv4, channel_id=channel_id).first()
    return None


def update_device_health(device, event_time):
    device.last_seen = timezone.now()
    device.last_event_time = event_time
    device.is_online = True
    device.save(update_fields=["last_seen", "last_event_time", "is_online", "updated_at"])


def has_known_face_identifier(employee_no):
    if not employee_no:
        return False
    return Prisoner.objects.filter(
        active_prisoner=True,
        face_employee_no=employee_no,
    ).exists()


def should_enqueue_payload(payload):
    payload = normalize_payload(payload)
    extracted = extract_event_fields(payload)
    if not extracted.employee_no:
        return False, _("EmployeeNo yo'q."), extracted

    if not has_known_face_identifier(extracted.employee_no):
        return (
            False,
            _("Bazadagi mahkumning face_employee_no maydoni bilan mos kelmadi."),
            extracted,
        )

    device = resolve_device(payload)
    if not device or not device.is_active:
        return False, _("Qurilma topilmadi yoki nofaol."), extracted

    return True, "", extracted


def sync_attendance_prisoners(attendance_object, *, target_date=None):
    target_date = target_date or timezone.localdate()
    desired_ids = list(
        Prisoner.objects.filter(
            active_prisoner=True,
            region=attendance_object.region,
            colony=attendance_object.colony,
            place_object=attendance_object.object,
        ).values_list("id", flat=True)
    )
    existing_ids = set(
        AttendancePrisoner.objects.filter(
            attendance_object=attendance_object,
            date=target_date,
        ).values_list("prisoner_id", flat=True)
    )
    missing_ids = [prisoner_id for prisoner_id in desired_ids if prisoner_id not in existing_ids]

    if missing_ids:
        AttendancePrisoner.objects.bulk_create(
            [
                AttendancePrisoner(
                    attendance_object=attendance_object,
                    prisoner_id=prisoner_id,
                    date=target_date,
                )
                for prisoner_id in missing_ids
            ],
            ignore_conflicts=True,
        )

    AttendancePrisoner.objects.filter(
        attendance_object=attendance_object,
        date=target_date,
    ).exclude(prisoner_id__in=desired_ids).exclude(records__isnull=False).delete()

    return AttendancePrisoner.objects.filter(
        attendance_object=attendance_object,
        date=target_date,
    )


def assign_object_prisoners_from_placement(attendance_object, *, target_date=None):
    target_date = target_date or timezone.localdate()
    before_count = AttendancePrisoner.objects.filter(
        attendance_object=attendance_object,
        date=target_date,
    ).count()
    after_count = sync_attendance_prisoners(
        attendance_object,
        target_date=target_date,
    ).count()
    return max(after_count - before_count, 0)


def sync_object_record_counts(object_record):
    total_prisoners = AttendancePrisoner.objects.filter(
        attendance_object=object_record.attendance_object,
        date=object_record.date,
    ).count()
    present_count = AttendanceRecord.objects.filter(
        attendance_object_record=object_record,
        status=AttendanceRecordStatus.PRESENT,
    ).count()
    missed_count = AttendanceRecord.objects.filter(
        attendance_object_record=object_record,
        status=AttendanceRecordStatus.MISSED,
    ).count()

    object_record.total_prisoners = total_prisoners
    object_record.present_count = present_count
    object_record.missed_count = missed_count
    object_record.save(
        update_fields=[
            "total_prisoners",
            "present_count",
            "missed_count",
            "updated_at",
        ]
    )
    return object_record


def ensure_object_record(attendance_object, time_slot, *, target_date=None, now=None):
    target_date = target_date or timezone.localdate()
    now = now or timezone.now()
    sync_attendance_prisoners(attendance_object, target_date=target_date)
    started_at = build_occurrence_start(time_slot, target_date)
    finished_at = build_occurrence_finish(time_slot, target_date)

    record, _created = AttendanceObjectRecord.objects.get_or_create(
        attendance_object=attendance_object,
        time_slot=time_slot,
        date=target_date,
        defaults={
            "started_at": started_at,
            "finished_at": finished_at,
        },
    )

    changed = False
    if record.started_at != started_at:
        record.started_at = started_at
        changed = True
    if record.finished_at != finished_at:
        record.finished_at = finished_at
        changed = True

    previous_status = record.status
    record.sync_status(now=now)
    if previous_status != record.status:
        changed = True

    total_prisoners = AttendancePrisoner.objects.filter(
        attendance_object=attendance_object,
        date=target_date,
    ).count()
    if total_prisoners != record.total_prisoners:
        record.total_prisoners = total_prisoners
        changed = True

    if changed:
        record.save(
            update_fields=[
                "started_at",
                "finished_at",
                "status",
                "total_prisoners",
                "updated_at",
            ]
        )
    return sync_object_record_counts(record)


def generate_daily_attendance_occurrences(target_date=None):
    target_date = target_date or timezone.localdate()
    created_count = 0
    queryset = AttendanceObject.objects.filter(is_active=True).prefetch_related(
        ACTIVE_TIME_SLOT_PREFETCH
    )
    for attendance_object in queryset:
        for time_slot in attendance_object.active_attendance_times_slots:
            _, created = AttendanceObjectRecord.objects.get_or_create(
                attendance_object=attendance_object,
                time_slot=time_slot,
                date=target_date,
                defaults={
                    "started_at": build_occurrence_start(time_slot, target_date),
                    "finished_at": build_occurrence_finish(time_slot, target_date),
                },
            )
            ensure_object_record(attendance_object, time_slot, target_date=target_date)
            created_count += int(created)
    return created_count


def sync_attendance_object_occurrences(attendance_object_id, *, target_date=None):
    target_date = target_date or timezone.localdate()
    attendance_object = (
        AttendanceObject.objects.filter(
            id=attendance_object_id,
            is_active=True,
        )
        .prefetch_related(ACTIVE_TIME_SLOT_PREFETCH)
        .first()
    )
    if attendance_object is None:
        return

    sync_attendance_prisoners(attendance_object, target_date=target_date)
    for time_slot in attendance_object.active_attendance_times_slots:
        ensure_object_record(attendance_object, time_slot, target_date=target_date)


def sync_attendance_windows(now=None):
    now = now or timezone.now()
    target_dates = get_sync_window_dates(now)
    for target_date in target_dates:
        generate_daily_attendance_occurrences(target_date=target_date)

    for object_record in AttendanceObjectRecord.objects.select_related(
        "attendance_object",
        "time_slot",
    ).filter(
        attendance_object__is_active=True,
        date__in=target_dates,
    ):
        ensure_object_record(
            object_record.attendance_object,
            object_record.time_slot,
            target_date=object_record.date,
            now=now,
        )


def _set_assignment_status(attendance_prisoner, status):
    if attendance_prisoner.status != status:
        attendance_prisoner.status = status
        attendance_prisoner.save(update_fields=["status", "updated_at"])


def upsert_present_attendance_record(
    *,
    attendance_object_record,
    attendance_prisoner,
    prisoner,
    recorded_at,
    note,
):
    record, created = AttendanceRecord.objects.get_or_create(
        attendance_object_record=attendance_object_record,
        attendance_prisoner=attendance_prisoner,
        defaults={
            "prisoner": prisoner,
            "timestamp": recorded_at,
            "status": AttendanceRecordStatus.PRESENT,
            "note": note,
        },
    )

    if created:
        _set_assignment_status(attendance_prisoner, AttendanceRecordStatus.PRESENT)
        sync_object_record_counts(attendance_object_record)
        return record, "created"

    if record.status == AttendanceRecordStatus.PRESENT:
        return record, "duplicate"

    record.status = AttendanceRecordStatus.PRESENT
    record.timestamp = recorded_at
    record.prisoner = prisoner
    record.note = note
    record.save(update_fields=["status", "timestamp", "prisoner", "note", "updated_at"])
    _set_assignment_status(attendance_prisoner, AttendanceRecordStatus.PRESENT)
    sync_object_record_counts(attendance_object_record)
    return record, "updated"


def create_missed_records_for_finished_session(object_record):
    updated_count = 0
    assignments = AttendancePrisoner.objects.select_related("prisoner").filter(
        attendance_object=object_record.attendance_object,
        date=object_record.date,
        prisoner__active_prisoner=True,
    )
    for assignment in assignments:
        record, created = AttendanceRecord.objects.get_or_create(
            attendance_object_record=object_record,
            attendance_prisoner=assignment,
            defaults={
                "prisoner": assignment.prisoner,
                "timestamp": object_record.finished_at,
                "status": AttendanceRecordStatus.MISSED,
                "note": _("Yo'qlama tugaguncha attendance belgilanmadi."),
            },
        )
        if created:
            _set_assignment_status(assignment, AttendanceRecordStatus.MISSED)
            updated_count += 1
            continue
        if record.status != AttendanceRecordStatus.PRESENT:
            record.status = AttendanceRecordStatus.MISSED
            record.timestamp = object_record.finished_at
            record.note = _("Yo'qlama tugaguncha attendance belgilanmadi.")
            record.save(update_fields=["status", "timestamp", "note", "updated_at"])
            _set_assignment_status(assignment, AttendanceRecordStatus.MISSED)
            updated_count += 1
    sync_object_record_counts(object_record)
    return updated_count


def close_finished_sessions(now=None):
    now = now or timezone.now()
    sync_attendance_windows(now=now)
    total = 0
    closing_queryset = AttendanceObjectRecord.objects.filter(
        finished_at__lte=now,
        status__in=(
            AttendanceSessionStatus.SCHEDULED,
            AttendanceSessionStatus.ACTIVE,
        ),
    )
    for object_record in closing_queryset:
        object_record.sync_status(now=now)
        object_record.save(update_fields=["status", "updated_at"])
        total += create_missed_records_for_finished_session(object_record)
    return total


def finalize_attendance_session(object_record, *, now=None, force=False):
    now = now or timezone.now()
    if force:
        object_record.status = AttendanceSessionStatus.FINISHED
        object_record.save(update_fields=["status", "updated_at"])
    else:
        object_record.sync_status(now=now)
        object_record.save(update_fields=["status", "updated_at"])

    if object_record.status == AttendanceSessionStatus.FINISHED:
        return create_missed_records_for_finished_session(object_record)
    return 0


def find_attendance_object_record(device, event_time):
    target_date = to_local_date(event_time)
    generate_daily_attendance_occurrences(target_date=target_date)
    return (
        AttendanceObjectRecord.objects.select_related("attendance_object", "time_slot")
        .filter(
            attendance_object__region=device.region,
            attendance_object__colony=device.colony,
            attendance_object__object=device.object,
            date=target_date,
            started_at__lte=event_time,
            finished_at__gte=event_time,
        )
        .order_by("started_at")
        .first()
    )


def find_attendance_prisoner(object_record, extracted):
    queryset = AttendancePrisoner.objects.select_related("prisoner").filter(
        attendance_object=object_record.attendance_object,
        date=object_record.date,
        prisoner__active_prisoner=True,
    )

    if extracted.employee_no:
        assignment = queryset.filter(prisoner__face_employee_no=extracted.employee_no).first()
        if assignment:
            return assignment

    if extracted.person_name:
        return queryset.filter(prisoner__full_name__iexact=extracted.person_name).first()
    return None


@transaction.atomic
def process_faceid_event(payload):
    payload = normalize_payload(payload)
    extracted = extract_event_fields(payload)
    device = resolve_device(payload)

    event = FaceIDEvent.objects.create(
        device=device,
        received_at=timezone.now(),
        event_time=extracted.event_time,
        event_type=extracted.event_type,
        event_state=extracted.event_state,
        major_event_type=extracted.major_event_type,
        sub_event_type=extracted.sub_event_type,
        serial_no=extracted.serial_no,
        verify_no=extracted.verify_no,
        employee_no=extracted.employee_no,
        person_name=extracted.person_name,
        current_verify_mode=extracted.current_verify_mode,
        attendance_status=extracted.attendance_status,
        status_value=extracted.status_value,
        ip_address=extracted.ip_address,
        mac_address=extracted.mac_address,
        channel_id=extracted.channel_id,
        event_device_id=extracted.event_device_id,
        raw_payload=payload,
    )

    if not device or not device.is_active:
        return event

    update_device_health(device, extracted.event_time)
    object_record = find_attendance_object_record(device, extracted.event_time)
    if object_record is None:
        return event

    attendance_prisoner = find_attendance_prisoner(object_record, extracted)
    if attendance_prisoner is None:
        return event

    upsert_present_attendance_record(
        attendance_object_record=object_record,
        attendance_prisoner=attendance_prisoner,
        prisoner=attendance_prisoner.prisoner,
        recorded_at=extracted.event_time,
        note=_("Muvaffaqiyatli FaceID event orqali attendance belgilandi."),
    )
    return event
