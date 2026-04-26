from django.db.models import Count, IntegerField, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.common.api.v1.GuinDashboard.services import normalize_language_code, serialize_reference

from .choices import AttendanceAssignmentStatus, AttendanceRecordStatus, AttendanceSessionStatus
from .models import AttendanceRecord, AttendanceTimeObject, AttendanceTimePrisoner
from .services import (
    generate_daily_attendance_occurrences,
    get_session_display_status,
    sync_attendance_windows,
)


def get_requested_dashboard_date(params):
    requested_date = parse_date(params.get("date")) if params.get("date") else None
    if requested_date is None and not params.get("attendance_time"):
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


def apply_dashboard_filters(queryset, params, *, object_field_prefix, time_field_prefix):
    if params.get("region"):
        queryset = queryset.filter(**{f"{object_field_prefix}region_id": params["region"]})
    if params.get("colony"):
        queryset = queryset.filter(**{f"{object_field_prefix}colony_id": params["colony"]})
    if params.get("object"):
        queryset = queryset.filter(**{f"{object_field_prefix}object_id": params["object"]})
    if params.get("attendance_time"):
        queryset = queryset.filter(**{f"{time_field_prefix}id": params["attendance_time"]})
    if params.get("session_status"):
        queryset = queryset.filter(**{f"{time_field_prefix}status": params["session_status"]})
    if params.get("time_type"):
        queryset = queryset.filter(**{f"{time_field_prefix}time_type": params["time_type"]})

    requested_date = get_requested_dashboard_date(params)
    if requested_date is not None:
        queryset = queryset.filter(**{f"{time_field_prefix}starts_at__date": requested_date})
    return queryset


def build_attendance_scope_queryset(user, params):
    requested_date = get_requested_dashboard_date(params)
    if requested_date is not None:
        generate_daily_attendance_occurrences(requested_date)
    sync_attendance_windows(now=timezone.now())

    queryset = AttendanceTimeObject.objects.select_related(
        "attendance_time",
        "attendance_object",
        "attendance_object__region",
        "attendance_object__colony",
        "attendance_object__object",
    )
    queryset = apply_role_scope(queryset, user, object_field_prefix="attendance_object__")
    queryset = apply_dashboard_filters(
        queryset,
        params,
        object_field_prefix="attendance_object__",
        time_field_prefix="attendance_time__",
    )
    return queryset


def should_include_session(session, params, *, now=None):
    now = now or timezone.now()
    requested_status = params.get("session_status")
    display_status = get_session_display_status(session, now=now)

    if requested_status:
        if requested_status == AttendanceSessionStatus.SCHEDULED:
            return now < session.starts_at
        return display_status == requested_status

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


def format_dashboard_date(session) -> str:
    return timezone.localtime(session.starts_at).date().isoformat()


def format_dashboard_time_range(session) -> str:
    start = timezone.localtime(session.starts_at).strftime("%H:%M")
    end = timezone.localtime(session.window_end).strftime("%H:%M")
    return f"{start}-{end}"


def get_status_label(display_status: str | None) -> str | None:
    labels = {
        AttendanceSessionStatus.ACTIVE: "Faol",
        AttendanceSessionStatus.FINISHED: "Yakunlangan",
    }
    return labels.get(display_status)


def get_object_level_dashboard(user, params):
    language_code = normalize_language_code(params.get("lang"))
    now = timezone.now()
    queryset = build_attendance_scope_queryset(user, params)

    assigned_subquery = (
        AttendanceTimePrisoner.objects.filter(
            attendance_time=OuterRef("attendance_time_id"),
            attendance_prisoner__attendance_object=OuterRef("attendance_object_id"),
            attendance_prisoner__status=AttendanceAssignmentStatus.ACTIVE,
            attendance_prisoner__prisoner__active_prisoner=True,
        )
        .values("attendance_time")
        .annotate(total=Count("id"))
        .values("total")[:1]
    )
    present_subquery = (
        AttendanceRecord.objects.filter(
            attendance_time=OuterRef("attendance_time_id"),
            attendance_object=OuterRef("attendance_object_id"),
            status=AttendanceRecordStatus.PRESENT,
        )
        .values("attendance_time")
        .annotate(total=Count("id"))
        .values("total")[:1]
    )
    missed_subquery = (
        AttendanceRecord.objects.filter(
            attendance_time=OuterRef("attendance_time_id"),
            attendance_object=OuterRef("attendance_object_id"),
            status=AttendanceRecordStatus.MISSED,
        )
        .values("attendance_time")
        .annotate(total=Count("id"))
        .values("total")[:1]
    )

    queryset = queryset.annotate(
        total_prisoners=Coalesce(
            Subquery(assigned_subquery, output_field=IntegerField()), Value(0)
        ),
        present_count=Coalesce(Subquery(present_subquery, output_field=IntegerField()), Value(0)),
        missed_count=Coalesce(Subquery(missed_subquery, output_field=IntegerField()), Value(0)),
    ).order_by(
        "attendance_time__starts_at", "attendance_object__region_id", "attendance_object__colony_id"
    )

    items = []
    active_sessions_count = 0
    finished_sessions_count = 0
    for row in queryset:
        session = row.attendance_time
        if not should_include_session(session, params, now=now):
            continue

        display_status = get_session_display_status(session, now=now)
        if display_status == AttendanceSessionStatus.ACTIVE:
            active_sessions_count += 1
        elif display_status == AttendanceSessionStatus.FINISHED:
            finished_sessions_count += 1

        total_prisoners = row.total_prisoners or 0
        present_count = row.present_count or 0
        missed_count = row.missed_count or 0
        if display_status == AttendanceSessionStatus.FINISHED:
            missed_count = max(missed_count, total_prisoners - present_count)
            pending_count = 0
        else:
            pending_count = max(total_prisoners - present_count - missed_count, 0)
        progress = (present_count / total_prisoners) * 100 if total_prisoners else 0
        items.append(
            {
                "attendance_time_id": session.id,
                "attendance_time": {
                    "id": session.id,
                    "starts_at": session.starts_at,
                    "ends_at": session.ends_at,
                    "status": session.status,
                    "time_type": session.time_type,
                },
                "display_status": display_status,
                "status_label": get_status_label(display_status),
                "date": format_dashboard_date(session),
                "time_range": format_dashboard_time_range(session),
                "region": serialize_reference(
                    row.attendance_object.region, language_code=language_code
                ),
                "colony": serialize_reference(
                    row.attendance_object.colony, language_code=language_code
                ),
                "object": serialize_reference(
                    row.attendance_object.object, language_code=language_code
                ),
                "region_name": row.attendance_object.region.name,
                "colony_name": row.attendance_object.colony.name,
                "object_name": row.attendance_object.object.name,
                "attendance_object_id": row.attendance_object_id,
                "total_prisoners": total_prisoners,
                "present_count": present_count,
                "pending_count": pending_count,
                "missed_count": missed_count,
                "progress_percentage": round(progress, 2),
                "progress_text": f"{present_count}/{total_prisoners}",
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


def get_prisoner_level_dashboard(user, params):
    language_code = normalize_language_code(params.get("lang"))
    now = timezone.now()
    sync_attendance_windows(now=now)
    queryset = AttendanceTimePrisoner.objects.select_related(
        "attendance_time",
        "attendance_prisoner",
        "attendance_prisoner__attendance_object",
        "attendance_prisoner__attendance_object__region",
        "attendance_prisoner__attendance_object__colony",
        "attendance_prisoner__attendance_object__object",
        "attendance_prisoner__prisoner",
        "attendance_prisoner__prisoner__status",
    ).filter(
        attendance_prisoner__status=AttendanceAssignmentStatus.ACTIVE,
        attendance_prisoner__prisoner__active_prisoner=True,
    )
    queryset = apply_role_scope(
        queryset, user, object_field_prefix="attendance_prisoner__attendance_object__"
    )
    queryset = apply_dashboard_filters(
        queryset,
        params,
        object_field_prefix="attendance_prisoner__attendance_object__",
        time_field_prefix="attendance_time__",
    )

    record_status_subquery = AttendanceRecord.objects.filter(
        attendance_time=OuterRef("attendance_time_id"),
        attendance_prisoner=OuterRef("attendance_prisoner_id"),
    ).values("status")[:1]
    recorded_at_subquery = AttendanceRecord.objects.filter(
        attendance_time=OuterRef("attendance_time_id"),
        attendance_prisoner=OuterRef("attendance_prisoner_id"),
    ).values("recorded_at")[:1]

    queryset = queryset.annotate(
        record_status=Subquery(record_status_subquery),
        recorded_at=Subquery(recorded_at_subquery),
    ).order_by("attendance_time__starts_at", "attendance_prisoner__prisoner__full_name")

    requested_result_status = params.get("result_status")
    items = []
    for row in queryset:
        session = row.attendance_time
        if not should_include_session(session, params, now=now):
            continue

        computed_status = compute_result_status(session, row.record_status, now=now)
        if computed_status is None:
            continue

        if requested_result_status and computed_status != requested_result_status:
            continue

        assignment = row.attendance_prisoner
        prisoner = assignment.prisoner
        items.append(
            {
                "attendance_time_id": session.id,
                "attendance_time": {
                    "id": session.id,
                    "starts_at": session.starts_at,
                    "ends_at": session.ends_at,
                    "status": session.status,
                    "time_type": session.time_type,
                },
                "display_status": get_session_display_status(session, now=now),
                "status_label": get_status_label(get_session_display_status(session, now=now)),
                "date": format_dashboard_date(session),
                "time_range": format_dashboard_time_range(session),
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
                "region_name": assignment.attendance_object.region.name,
                "colony_name": assignment.attendance_object.colony.name,
                "object_name": assignment.attendance_object.object.name,
                "prisoner": {
                    "id": prisoner.id,
                    "full_name": prisoner.full_name,
                    "face_employee_no": prisoner.face_employee_no,
                },
                "result_status": computed_status,
                "recorded_at": row.recorded_at,
            }
        )
    return {"count": len(items), "items": items}
