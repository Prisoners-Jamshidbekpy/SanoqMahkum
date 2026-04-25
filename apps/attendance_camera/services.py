from __future__ import annotations

import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.attendance.choices import AttendanceAssignmentStatus, AttendanceRecordStatus
from apps.attendance.models import AttendanceRecord, AttendanceTimePrisoner
from apps.attendance.services import (
    generate_daily_attendance_occurrences,
    upsert_present_attendance_record,
)
from apps.prisoners.models import Prisoner

COMPARE_FACES_URL = getattr(
    settings,
    "ATTENDANCE_CAMERA_COMPARE_URL",
    "http://127.0.0.1:8333/compare-faces",
)


def get_prisoner_compare_image_url(prisoner: Prisoner, build_absolute_uri) -> str | None:
    image_field = prisoner.faceid_photo or prisoner.photo
    if not image_field:
        return None
    return build_absolute_uri(image_field.url)


def build_compare_payload(prisoner: Prisoner, front_images: list[str], build_absolute_uri) -> dict:
    normalized_front_images = [*front_images, "", "", ""][:3]
    return {
        "user_id": str(prisoner.id),
        "front_image1": normalized_front_images[0],
        "front_image2": normalized_front_images[1],
        "front_image3": normalized_front_images[2],
        "back_image": get_prisoner_compare_image_url(prisoner, build_absolute_uri) or "",
    }


def send_compare_request(payload: dict) -> dict:
    response = requests.post(COMPARE_FACES_URL, json=payload, timeout=30)
    response.raise_for_status()
    return response.json()


def find_prisoner_attendance_target(prisoner: Prisoner, *, compared_at=None):
    compared_at = compared_at or timezone.now()
    generate_daily_attendance_occurrences(target_date=timezone.localdate(compared_at))
    links = (
        AttendanceTimePrisoner.objects.select_related(
            "attendance_time",
            "attendance_prisoner",
            "attendance_prisoner__attendance_object",
        )
        .filter(
            attendance_prisoner__prisoner=prisoner,
            attendance_prisoner__status=AttendanceAssignmentStatus.ACTIVE,
            attendance_prisoner__prisoner__active_prisoner=True,
            attendance_time__starts_at__lte=compared_at,
            attendance_time__ends_at__gt=compared_at,
        )
        .order_by("-attendance_time__starts_at")
    )

    fallback_link = None
    for link in links:
        record = AttendanceRecord.objects.filter(
            attendance_time=link.attendance_time,
            prisoner=prisoner,
        ).first()
        if record and record.status == AttendanceRecordStatus.PRESENT:
            continue
        if record and record.status == AttendanceRecordStatus.MISSED:
            return link, record
        if record is None and fallback_link is None:
            fallback_link = link

    if fallback_link is not None:
        return fallback_link, None
    return None, None


@transaction.atomic
def mark_prisoner_present_via_mobile(prisoner: Prisoner, *, compared_at=None):
    compared_at = compared_at or timezone.now()
    link, _record = find_prisoner_attendance_target(prisoner, compared_at=compared_at)
    if link is None:
        return None

    note = "Mobil kamera compare-faces orqali attendance belgilandi."
    updated_record, _ = upsert_present_attendance_record(
        attendance_time=link.attendance_time,
        attendance_object=link.attendance_prisoner.attendance_object,
        attendance_prisoner=link.attendance_prisoner,
        prisoner=prisoner,
        recorded_at=compared_at,
        note=note,
    )
    return updated_record
