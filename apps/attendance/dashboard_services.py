from collections import defaultdict

from django.utils import timezone, translation
from django.utils.dateparse import parse_date

from apps.common.api.created_at_params import apply_created_at_from_mapping
from apps.common.api.v1.GuinDashboard.services import (
    get_translated_attr,
    normalize_language_code,
    serialize_reference,
)

from .choices import AttendanceRecordStatus, AttendanceSessionStatus
from .models import AttendanceObjectRecord, AttendancePrisoner, AttendanceRecord
from .services import (
    generate_daily_attendance_occurrences,
    get_session_display_status,
    sync_attendance_windows,
)

OBJECT_RECORD_SELECT_RELATED = (
    "attendance_object",
    "attendance_object__region",
    "attendance_object__colony",
    "attendance_object__colony__province",
    "attendance_object__colony__province__region",
    "attendance_object__object",
    "attendance_object__object__colony",
    "attendance_object__object__colony__province",
    "attendance_object__object__colony__province__region",
    "attendance_object__object__object_type",
    "time_slot",
)

ASSIGNMENT_SELECT_RELATED = (
    "prisoner",
    "attendance_object",
    "attendance_object__region",
    "attendance_object__colony",
    "attendance_object__colony__province",
    "attendance_object__colony__province__region",
    "attendance_object__object",
    "attendance_object__object__colony",
    "attendance_object__object__colony__province",
    "attendance_object__object__colony__province__region",
    "attendance_object__object__object_type",
)


def _parse_optional_bool(value):
    """Query stringdan ixtiyoriy boolean (berilmasa None)."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    s = str(value).lower().strip()
    if s in ("1", "true", "yes", "on"):
        return True
    if s in ("0", "false", "no", "off"):
        return False
    return None


def get_requested_dashboard_date(params, *, default_to_today=True):
    requested_date = parse_date(params.get("date")) if params.get("date") else None
    if requested_date is None and default_to_today and not params.get("attendance_time"):
        requested_date = timezone.localdate()
    return requested_date


def apply_role_scope(queryset, user, *, object_field_prefix):
    role = getattr(user, "role", None)
    if role in {"GUIN", "SUPERADMIN"}:
        return queryset
    if role in {"MINTAQA", "MINTAQA_ADMIN"}:
        return queryset.filter(**{f"{object_field_prefix}region_id": user.region_id})
    if role in {"MANZIL_KOLONIYA", "KALONIYA_ADMIN"}:
        queryset = queryset.filter(**{f"{object_field_prefix}colony_id": user.colony_id})
        if getattr(user, "object_id", None):
            queryset = queryset.filter(**{f"{object_field_prefix}object_id": user.object_id})
        return queryset
    if role == "INSPEKTOR":
        return queryset.filter(**{f"{object_field_prefix}object_id": user.object_id})
    return queryset.none()


def apply_dashboard_filters(queryset, params, *, object_field_prefix, default_to_today=True):
    if params.get("region"):
        queryset = queryset.filter(**{f"{object_field_prefix}region_id": params["region"]})
    if params.get("colony"):
        queryset = queryset.filter(**{f"{object_field_prefix}colony_id": params["colony"]})
    if params.get("object"):
        queryset = queryset.filter(**{f"{object_field_prefix}object_id": params["object"]})
    if params.get("attendance_time"):
        queryset = queryset.filter(id=params["attendance_time"])
    if params.get("session_status"):
        queryset = queryset.filter(status=params["session_status"])
    if params.get("time_type"):
        queryset = queryset.filter(time_slot__time_type=params["time_type"])
    emergency_check = _parse_optional_bool(params.get("emergency_check"))
    if emergency_check is not None:
        queryset = queryset.filter(time_slot__emergency_check=emergency_check)
    requirement_check = _parse_optional_bool(params.get("requirement_check"))
    if requirement_check is not None:
        queryset = queryset.filter(time_slot__requirement_check=requirement_check)

    requested_date = get_requested_dashboard_date(params, default_to_today=default_to_today)
    if requested_date is not None:
        queryset = queryset.filter(date=requested_date)
    queryset = apply_created_at_from_mapping(queryset, params)
    return queryset


def should_include_session(session, params, *, now=None):
    now = now or timezone.now()
    requested_status = params.get("session_status")
    display_status = get_session_display_status(session, now=now)
    if requested_status:
        return requested_status == display_status
    return display_status in {
        AttendanceSessionStatus.ACTIVE,
        AttendanceSessionStatus.FINISHED,
    }


def compute_result_status(session, record_status, *, now=None):
    if record_status:
        return record_status
    display_status = get_session_display_status(session, now=now)
    if display_status == AttendanceSessionStatus.FINISHED:
        return AttendanceRecordStatus.MISSED
    if display_status == AttendanceSessionStatus.ACTIVE:
        return "pending"
    return None


def format_dashboard_date(session):
    return session.date.isoformat()


def format_dashboard_time_range(session):
    start = timezone.localtime(session.started_at).strftime("%H:%M")
    end = timezone.localtime(session.finished_at).strftime("%H:%M")
    return f"{start}-{end}"


def get_status_label(display_status, *, language_code=None):
    if display_status is None:
        return None

    normalized_language = normalize_language_code(language_code)
    with translation.override(normalized_language):
        labels = {
            AttendanceSessionStatus.SCHEDULED: str(AttendanceSessionStatus.SCHEDULED.label),
            AttendanceSessionStatus.ACTIVE: str(AttendanceSessionStatus.ACTIVE.label),
            AttendanceSessionStatus.FINISHED: str(AttendanceSessionStatus.FINISHED.label),
            AttendanceSessionStatus.CANCELED: str(AttendanceSessionStatus.CANCELED.label),
        }
    return labels.get(display_status)


def _include_session_by_status(display_status, requested_status):
    if requested_status:
        return requested_status == display_status
    return display_status in {
        AttendanceSessionStatus.ACTIVE,
        AttendanceSessionStatus.FINISHED,
    }


def should_default_object_dashboard_to_today(user):
    return getattr(user, "role", None) not in {
        "GUIN",
        "SUPERADMIN",
        "MANZIL_KOLONIYA",
        "KALONIYA_ADMIN",
    }


def build_object_record_queryset(user, params, *, now=None, default_to_today=True):
    now = now or timezone.now()
    requested_date = get_requested_dashboard_date(params, default_to_today=default_to_today)
    if requested_date is not None:
        generate_daily_attendance_occurrences(requested_date)
    sync_attendance_windows(now=now)

    queryset = AttendanceObjectRecord.objects.select_related(*OBJECT_RECORD_SELECT_RELATED)
    queryset = apply_role_scope(queryset, user, object_field_prefix="attendance_object__")
    queryset = apply_dashboard_filters(
        queryset,
        params,
        object_field_prefix="attendance_object__",
        default_to_today=default_to_today,
    )
    return queryset.order_by("date", "started_at", "attendance_object__region_id")


def get_object_level_dashboard(user, params, *, now=None):
    language_code = normalize_language_code(params.get("lang"))
    now = now or timezone.now()
    queryset = build_object_record_queryset(
        user,
        params,
        now=now,
        default_to_today=should_default_object_dashboard_to_today(user),
    )
    queryset = queryset.order_by("-date", "-started_at", "attendance_object__region_id")
    requested_status = params.get("session_status")

    items = []
    active_sessions_count = 0
    finished_sessions_count = 0
    for row in queryset:
        display_status = get_session_display_status(row, now=now)
        if not _include_session_by_status(display_status, requested_status):
            continue

        if display_status == AttendanceSessionStatus.ACTIVE:
            active_sessions_count += 1
        elif display_status == AttendanceSessionStatus.FINISHED:
            finished_sessions_count += 1

        items.append(
            {
                "attendance_time_id": row.id,
                "attendance_time": {
                    "id": row.id,
                    "starts_at": row.started_at,
                    "ends_at": row.finished_at,
                    "status": row.status,
                    "time_type": row.time_slot.time_type,
                    "emergency_check": row.time_slot.emergency_check,
                    "requirement_check": row.time_slot.requirement_check,
                },
                "display_status": display_status,
                "status_label": get_status_label(display_status, language_code=language_code),
                "date": format_dashboard_date(row),
                "time_range": format_dashboard_time_range(row),
                "region": serialize_reference(
                    row.attendance_object.region,
                    language_code=language_code,
                ),
                "colony": serialize_reference(
                    row.attendance_object.colony,
                    language_code=language_code,
                ),
                "object": serialize_reference(
                    row.attendance_object.object,
                    language_code=language_code,
                ),
                "region_name": get_translated_attr(
                    row.attendance_object.region,
                    "name",
                    language_code,
                ),
                "province_name": get_translated_attr(
                    row.attendance_object.colony.province,
                    "name",
                    language_code,
                ),
                "colony_name": get_translated_attr(
                    row.attendance_object.colony,
                    "name",
                    language_code,
                ),
                "object_name": get_translated_attr(
                    row.attendance_object.object,
                    "name",
                    language_code,
                ),
                "attendance_object_id": row.attendance_object_id,
                "total_prisoners": row.total_prisoners,
                "present_count": row.present_count,
                "pending_count": row.pending_count,
                "missed_count": row.missed_count,
                "progress_percentage": round(
                    (row.present_count / row.total_prisoners) * 100,
                    2,
                )
                if row.total_prisoners
                else 0,
                "progress_text": row.progress_text,
            }
        )

    return {
        "count": len(items),
        "summary": {
            "active_sessions_count": active_sessions_count,
            "finished_sessions_count": finished_sessions_count,
        },
        "items": items,
    }


def get_prisoner_level_dashboard(user, params, *, now=None):
    role = getattr(user, "role", None)
    if role not in {
        "INSPEKTOR",
        "GUIN",
        "SUPERADMIN",
        "MINTAQA",
        "MINTAQA_ADMIN",
        "MANZIL_KOLONIYA",
        "KALONIYA_ADMIN",
    }:
        return {"count": 0, "items": []}

    language_code = normalize_language_code(params.get("lang"))
    now = now or timezone.now()
    requested_result_status = params.get("result_status")
    requested_status = params.get("session_status")
    object_records = build_object_record_queryset(
        user,
        params,
        now=now,
        default_to_today=should_default_object_dashboard_to_today(user),
    )
    object_records = object_records.order_by("-date", "-started_at", "attendance_object__region_id")

    visible_records = []
    attendance_object_ids = set()
    object_record_ids = []
    requested_dates = set()
    for object_record in object_records:
        display_status = get_session_display_status(object_record, now=now)
        if not _include_session_by_status(display_status, requested_status):
            continue
        visible_records.append((object_record, display_status))
        attendance_object_ids.add(object_record.attendance_object_id)
        object_record_ids.append(object_record.id)
        requested_dates.add(object_record.date)

    if not visible_records:
        return {"count": 0, "items": []}

    assignments_by_scope = defaultdict(list)
    assignments = AttendancePrisoner.objects.select_related(*ASSIGNMENT_SELECT_RELATED).filter(
        attendance_object_id__in=attendance_object_ids,
        date__in=requested_dates,
        prisoner__active_prisoner=True,
    )
    for assignment in assignments:
        assignments_by_scope[(assignment.attendance_object_id, assignment.date)].append(assignment)

    records_by_object_record_id = defaultdict(dict)
    records = AttendanceRecord.objects.filter(attendance_object_record_id__in=object_record_ids)
    for record in records:
        records_by_object_record_id[record.attendance_object_record_id][
            record.attendance_prisoner_id
        ] = record

    items = []
    for object_record, display_status in visible_records:
        assignments = assignments_by_scope[(object_record.attendance_object_id, object_record.date)]
        record_map = records_by_object_record_id[object_record.id]
        status_label = get_status_label(display_status, language_code=language_code)
        for assignment in assignments:
            record = record_map.get(assignment.id)
            computed_status = compute_result_status(
                object_record,
                record.status if record else None,
                now=now,
            )
            if computed_status is None:
                continue
            if requested_result_status and computed_status != requested_result_status:
                continue

            prisoner = assignment.prisoner
            items.append(
                {
                    "attendance_time_id": object_record.id,
                    "attendance_time": {
                        "id": object_record.id,
                        "starts_at": object_record.started_at,
                        "ends_at": object_record.finished_at,
                        "status": object_record.status,
                        "time_type": object_record.time_slot.time_type,
                        "emergency_check": object_record.time_slot.emergency_check,
                        "requirement_check": object_record.time_slot.requirement_check,
                    },
                    "display_status": display_status,
                    "status_label": status_label,
                    "date": format_dashboard_date(object_record),
                    "time_range": format_dashboard_time_range(object_record),
                    "attendance_object_id": assignment.attendance_object_id,
                    "attendance_prisoner_id": assignment.id,
                    "region": serialize_reference(
                        assignment.attendance_object.region,
                        language_code=language_code,
                    ),
                    "colony": serialize_reference(
                        assignment.attendance_object.colony,
                        language_code=language_code,
                    ),
                    "object": serialize_reference(
                        assignment.attendance_object.object,
                        language_code=language_code,
                    ),
                    "region_name": get_translated_attr(
                        assignment.attendance_object.region,
                        "name",
                        language_code,
                    ),
                    "province_name": get_translated_attr(
                        assignment.attendance_object.colony.province,
                        "name",
                        language_code,
                    ),
                    "colony_name": get_translated_attr(
                        assignment.attendance_object.colony,
                        "name",
                        language_code,
                    ),
                    "object_name": get_translated_attr(
                        assignment.attendance_object.object,
                        "name",
                        language_code,
                    ),
                    "prisoner": {
                        "id": prisoner.id,
                        "full_name": prisoner.full_name,
                        "face_employee_no": prisoner.face_employee_no,
                    },
                    "result_status": computed_status,
                    "recorded_at": record.timestamp if record else None,
                }
            )
    return {"count": len(items), "items": items}
