import json
from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .choices import (
    AttendanceAssignmentStatus,
    AttendanceRecordStatus,
    AttendanceSessionStatus,
    AttendanceStatusObject,
    FaceIDEventStatus,
)
from .models import (
    AttendancePrisoner,
    AttendanceRecord,
    AttendanceTime,
    AttendanceTimeObject,
    AttendanceTimePrisoner,
    FaceIDDevice,
    FaceIDEvent,
)

SUCCESS_FACE_SUB_EVENT_TYPES = {75, 76}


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
    )


def is_successful_face_event(payload):
    details = extract_event_fields(payload)

    if details.event_type != "AccessControllerEvent":
        return False, "AccessControllerEvent emas"
    if details.event_state and details.event_state != "active":
        return False, "Event active emas"
    if details.major_event_type is not None and details.major_event_type != 5:
        return False, "Access control success major event emas"

    verify_mode = (details.current_verify_mode or "").lower()
    is_face_mode = "face" in verify_mode or details.sub_event_type in SUCCESS_FACE_SUB_EVENT_TYPES
    if not is_face_mode:
        return False, "Face orqali muvaffaqiyatli o'tish emas"
    if "invalid" in verify_mode:
        return False, "Invalid verify mode"
    if details.status_value not in (None, 0):
        return False, "Status value muvaffaqiyatli emas"
    if (
        details.sub_event_type is not None
        and details.sub_event_type not in SUCCESS_FACE_SUB_EVENT_TYPES
    ):
        return False, "Qo'llab-quvvatlanmagan sub event type"

    return True, ""


def sync_attendance_windows(now=None):
    now = now or timezone.now()
    sessions = AttendanceTime.objects.filter(
        status__in=[
            AttendanceSessionStatus.SCHEDULED,
            AttendanceSessionStatus.ACTIVE,
        ]
    )

    changed_sessions = []
    for session in sessions:
        previous = session.status
        session.sync_status(now=now)
        if previous != session.status or session.finished_at or session.started_at:
            changed_sessions.append(session)

    if changed_sessions:
        AttendanceTime.objects.bulk_update(
            changed_sessions,
            ["status", "started_at", "finished_at", "ends_at"],
        )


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

    return AttendancePrisoner.objects.filter(
        faceid_identifier=employee_no,
        status=AttendanceAssignmentStatus.ACTIVE,
        prisoner__active_prisoner=True,
        attendance_object__status=AttendanceStatusObject.ACTIVE,
    ).exists()


def should_enqueue_payload(payload):
    payload = normalize_payload(payload)
    extracted = extract_event_fields(payload)
    is_successful, rejection_reason = is_successful_face_event(payload)
    if not is_successful:
        return False, rejection_reason, extracted

    if not extracted.employee_no:
        return False, "EmployeeNo yo'q, bazadagi FaceID bilan match qilib bo'lmaydi.", extracted

    if not has_known_face_identifier(extracted.employee_no):
        return False, "Bazadagi faceid_identifier bilan mos kelmadi.", extracted

    device = resolve_device(payload)
    if not device or not device.is_active:
        return False, "Device topilmadi yoki nofaol.", extracted

    return True, "", extracted


def find_active_attendance_link(device, event_time):
    link = (
        AttendanceTimeObject.objects.select_related("attendance_time", "attendance_object")
        .filter(
            attendance_object__status=AttendanceStatusObject.ACTIVE,
            attendance_object__region=device.region,
            attendance_object__colony=device.colony,
            attendance_object__object=device.object,
            attendance_time__status__in=[
                AttendanceSessionStatus.SCHEDULED,
                AttendanceSessionStatus.ACTIVE,
            ],
            attendance_time__starts_at__lte=event_time,
            attendance_time__ends_at__gt=event_time,
        )
        .order_by("attendance_time__starts_at")
        .first()
    )

    if not link:
        return None

    if link.attendance_time.status != AttendanceSessionStatus.ACTIVE:
        link.attendance_time.status = AttendanceSessionStatus.ACTIVE
        link.attendance_time.started_at = (
            link.attendance_time.started_at or link.attendance_time.starts_at
        )
        link.attendance_time.save(update_fields=["status", "started_at", "updated_at"])

    return link


def find_attendance_prisoner(attendance_link, extracted):
    qs = AttendanceTimePrisoner.objects.select_related(
        "attendance_prisoner",
        "attendance_prisoner__prisoner",
        "attendance_prisoner__attendance_object",
    ).filter(
        attendance_time=attendance_link.attendance_time,
        attendance_prisoner__attendance_object=attendance_link.attendance_object,
        attendance_prisoner__status=AttendanceAssignmentStatus.ACTIVE,
        attendance_prisoner__prisoner__active_prisoner=True,
    )

    if extracted.employee_no:
        match = qs.filter(attendance_prisoner__faceid_identifier=extracted.employee_no).first()
        if match:
            return match.attendance_prisoner

    if extracted.person_name:
        match = qs.filter(
            attendance_prisoner__prisoner__full_name__iexact=extracted.person_name
        ).first()
        if match:
            return match.attendance_prisoner

    return None


def create_missed_records_for_finished_session(attendance_time):
    assigned_ids = AttendanceTimePrisoner.objects.filter(
        attendance_time=attendance_time,
        attendance_prisoner__status=AttendanceAssignmentStatus.ACTIVE,
    ).values_list("attendance_prisoner_id", flat=True)

    if not assigned_ids:
        return 0

    existing_assignment_ids = set(
        AttendanceRecord.objects.filter(attendance_time=attendance_time).values_list(
            "attendance_prisoner_id", flat=True
        )
    )

    rows = []
    for time_prisoner in AttendanceTimePrisoner.objects.select_related(
        "attendance_prisoner",
        "attendance_prisoner__prisoner",
        "attendance_prisoner__attendance_object",
    ).filter(attendance_time=attendance_time, attendance_prisoner_id__in=assigned_ids):
        assignment = time_prisoner.attendance_prisoner
        if assignment.id in existing_assignment_ids:
            continue

        rows.append(
            AttendanceRecord(
                attendance_time=attendance_time,
                attendance_object=assignment.attendance_object,
                attendance_prisoner=assignment,
                prisoner=assignment.prisoner,
                status=AttendanceRecordStatus.MISSED,
                recorded_at=attendance_time.window_end,
                note="1 soatlik attendance oynasida muvaffaqiyatli face event kelmadi.",
            )
        )

    if rows:
        AttendanceRecord.objects.bulk_create(rows, ignore_conflicts=True)

    return len(rows)


def close_finished_sessions(now=None):
    now = now or timezone.now()
    sync_attendance_windows(now=now)
    finished_sessions = AttendanceTime.objects.filter(
        status=AttendanceSessionStatus.FINISHED,
        ends_at__lte=now,
    )

    total = 0
    for session in finished_sessions:
        total += create_missed_records_for_finished_session(session)
    return total


def finalize_attendance_session(attendance_time, *, now=None, force=False):
    now = now or timezone.now()
    attendance_time.sync_status(now=now)

    if force and attendance_time.status != AttendanceSessionStatus.CANCELED:
        attendance_time.status = AttendanceSessionStatus.FINISHED
        attendance_time.started_at = attendance_time.started_at or attendance_time.starts_at
        attendance_time.finished_at = attendance_time.finished_at or now

    attendance_time.save(
        update_fields=["status", "started_at", "finished_at", "ends_at", "updated_at"]
    )

    if attendance_time.status == AttendanceSessionStatus.FINISHED:
        return create_missed_records_for_finished_session(attendance_time)
    return 0


@transaction.atomic
def process_faceid_event(payload):
    payload = normalize_payload(payload)
    extracted = extract_event_fields(payload)
    sync_attendance_windows(now=extracted.event_time)
    device = resolve_device(payload)

    duplicate_event = None
    if device and extracted.serial_no is not None:
        duplicate_event = FaceIDEvent.objects.filter(
            device=device,
            serial_no=extracted.serial_no,
        ).first()
    if duplicate_event:
        return duplicate_event

    event = FaceIDEvent.objects.create(
        device=device,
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
        raw_payload=payload,
    )

    if device:
        update_device_health(device, extracted.event_time)

    is_successful, rejection_reason = is_successful_face_event(payload)
    event.is_face_event = "face" in (extracted.current_verify_mode or "").lower()
    event.is_successful = is_successful

    if not is_successful:
        event.processing_status = FaceIDEventStatus.IGNORED
        event.processing_note = rejection_reason
        event.save(
            update_fields=[
                "is_face_event",
                "is_successful",
                "processing_status",
                "processing_note",
                "updated_at",
            ]
        )
        return event

    if not device or not device.is_active:
        event.processing_status = FaceIDEventStatus.IGNORED
        event.processing_note = "Device topilmadi yoki nofaol."
        event.save(
            update_fields=[
                "is_face_event",
                "is_successful",
                "processing_status",
                "processing_note",
                "updated_at",
            ]
        )
        return event

    attendance_link = find_active_attendance_link(device, extracted.event_time)
    if not attendance_link:
        event.processing_status = FaceIDEventStatus.IGNORED
        event.processing_note = "Event faol 1 soatlik attendance oynasiga tushmadi."
        event.save(
            update_fields=[
                "is_face_event",
                "is_successful",
                "processing_status",
                "processing_note",
                "updated_at",
            ]
        )
        return event

    assignment = find_attendance_prisoner(attendance_link, extracted)
    event.attendance_time = attendance_link.attendance_time

    if not assignment:
        event.processing_status = FaceIDEventStatus.UNMATCHED
        event.processing_note = "Mahkum assignment topilmadi."
        event.save(
            update_fields=[
                "attendance_time",
                "is_face_event",
                "is_successful",
                "processing_status",
                "processing_note",
                "updated_at",
            ]
        )
        return event

    event.prisoner = assignment.prisoner
    event.attendance_prisoner = assignment

    record, created = AttendanceRecord.objects.get_or_create(
        attendance_time=attendance_link.attendance_time,
        prisoner=assignment.prisoner,
        defaults={
            "attendance_object": attendance_link.attendance_object,
            "attendance_prisoner": assignment,
            "device": device,
            "event": event,
            "status": AttendanceRecordStatus.PRESENT,
            "recorded_at": extracted.event_time,
            "note": "Muvaffaqiyatli face event orqali belgilandi.",
        },
    )

    if created:
        event.processing_status = FaceIDEventStatus.ACCEPTED
        event.processing_note = "Attendance muvaffaqiyatli yozildi."
    else:
        event.processing_status = FaceIDEventStatus.DUPLICATE
        event.processing_note = "Mahkum shu attendance oynasida allaqachon belgilangan."

    event.save(
        update_fields=[
            "attendance_time",
            "prisoner",
            "attendance_prisoner",
            "is_face_event",
            "is_successful",
            "processing_status",
            "processing_note",
            "updated_at",
        ]
    )
    return event
