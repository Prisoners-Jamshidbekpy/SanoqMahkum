from __future__ import annotations

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.attendance.models import AttendanceObjectRecord, AttendancePrisoner, AttendanceRecord
from apps.attendance.services import (
    generate_daily_attendance_occurrences,
    upsert_present_attendance_record,
)
from apps.prisoners.models import Prisoner

from .compare_engine import compare_faces_payload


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
    return compare_faces_payload(payload)


def find_prisoner_attendance_target(prisoner: Prisoner, *, compared_at=None):
    compared_at = compared_at or timezone.now()
    target_date = timezone.localdate(compared_at)
    generate_daily_attendance_occurrences(target_date=target_date)

    object_record = (
        AttendanceObjectRecord.objects.select_related("attendance_object", "time_slot")
        .filter(
            date=target_date,
            started_at__lte=compared_at,
            finished_at__gte=compared_at,
            attendance_object__attendance_prisoners__prisoner=prisoner,
            attendance_object__attendance_prisoners__date=target_date,
        )
        .order_by("-started_at")
        .first()
    )
    if object_record is None:
        return None, None, None

    assignment = AttendancePrisoner.objects.filter(
        attendance_object=object_record.attendance_object,
        prisoner=prisoner,
        date=target_date,
    ).first()
    if assignment is None:
        return None, None, None

    record = AttendanceRecord.objects.filter(
        attendance_object_record=object_record,
        attendance_prisoner=assignment,
    ).first()
    return object_record, assignment, record


@transaction.atomic
def mark_prisoner_present_via_mobile(prisoner: Prisoner, *, compared_at=None):
    compared_at = compared_at or timezone.now()
    object_record, assignment, _record = find_prisoner_attendance_target(
        prisoner,
        compared_at=compared_at,
    )
    if object_record is None or assignment is None:
        return None

    updated_record, _operation = upsert_present_attendance_record(
        attendance_object_record=object_record,
        attendance_prisoner=assignment,
        prisoner=prisoner,
        recorded_at=compared_at,
        note=_("Mobil kamera compare-faces orqali attendance belgilandi."),
    )
    return updated_record
