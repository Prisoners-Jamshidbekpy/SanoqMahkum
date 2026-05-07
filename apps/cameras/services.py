from __future__ import annotations

import logging
import os
import random
from datetime import timedelta
from xml.etree import ElementTree as ET

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _
from django_celery_beat.models import IntervalSchedule, PeriodicTask

from .image_utils import raw_bytes_to_jpeg_content
from .models import CameraDevice, HumanDetectionEvent

logger = logging.getLogger(__name__)
FAKE_HUMAN_DETECTION_TASK_NAME = "Cameras: generate fake human detection events"
FAKE_CAMERA_IPS = (
    "192.168.88.230",
    "192.168.88.231",
    "192.168.88.232",
    "192.168.88.233",
    "192.168.88.237",
    "192.168.88.2",
    "192.168.88.4",
    "192.168.88.5",
)


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


def get_human_detection_event_list_queryset():
    return HumanDetectionEvent.objects.select_related(
        "camera_device",
        "camera_device__object",
        "camera_device__object__colony",
        "camera_device__object__colony__province",
    ).order_by("-timestamp", "-id")


def scope_human_detection_events_for_user(queryset, user):
    if not user.is_authenticated:
        return queryset.none()
    if getattr(user, "is_superuser", False):
        return queryset
    role = getattr(user, "role", None)
    if role in {"SUPERADMIN", "GUIN"}:
        return queryset
    if role in {"MINTAQA", "MINTAQA_ADMIN"} and getattr(user, "region_id", None):
        return queryset.filter(camera_device__object__colony__province__region_id=user.region_id)
    if role in {"MANZIL_KOLONIYA", "KALONIYA_ADMIN"} and getattr(user, "colony_id", None):
        if getattr(user, "object_id", None):
            return queryset.filter(
                camera_device__object__colony_id=user.colony_id,
                camera_device__object_id=user.object_id,
            )
        return queryset.filter(camera_device__object__colony_id=user.colony_id)
    if role == "INSPEKTOR" and getattr(user, "object_id", None):
        return queryset.filter(camera_device__object_id=user.object_id)
    return queryset.none()


class CameraEventParseError(ValueError):
    pass


class CameraEventSkipError(ValueError):
    pass


def _random_delay_seconds() -> int:
    return random.randint(5, 15)


def _strip_xml_namespaces(element):
    for child in element.iter():
        if "}" in child.tag:
            child.tag = child.tag.split("}", 1)[1]
    return element


def _read_xml_payload(xml_source) -> str:
    if xml_source is None:
        raise CameraEventParseError("XML payload topilmadi.")

    if hasattr(xml_source, "read"):
        raw_value = xml_source.read()
        if hasattr(xml_source, "seek"):
            xml_source.seek(0)
    else:
        raw_value = xml_source

    if isinstance(raw_value, bytes):
        return raw_value.decode("utf-8", errors="ignore")
    return str(raw_value)


def _parse_event_timestamp(value):
    if not value:
        return timezone.now()

    parsed = parse_datetime(value)
    if parsed is None:
        return timezone.now()
    if timezone.is_naive(parsed):
        return timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def parse_human_detection_event(xml_source):
    xml_payload = _read_xml_payload(xml_source).strip()
    if not xml_payload:
        raise CameraEventParseError("XML payload bo'sh.")

    try:
        root = ET.fromstring(xml_payload)
    except ET.ParseError as exc:
        raise CameraEventParseError("XML payload o'qib bo'lmadi.") from exc

    root = _strip_xml_namespaces(root)

    event_type = (root.findtext("eventType") or "").strip()
    event_state = (root.findtext("eventState") or "").strip()
    detection_target = (root.findtext(".//detectionTarget") or "").strip().lower()
    picture_trans_type = (root.findtext("detectionPictureTransType") or "").strip() or None
    picture_count_raw = (root.findtext("detectionPicturesNumber") or "").strip()
    try:
        picture_count = int(picture_count_raw) if picture_count_raw else None
    except ValueError:
        picture_count = None

    if event_type.lower() != "fielddetection":
        raise CameraEventSkipError("Faqat fielddetection human event saqlanadi.")
    if event_state and event_state != "active":
        raise CameraEventParseError("Event active holatda emas.")
    if detection_target != "human":
        raise CameraEventSkipError("Faqat human target event saqlanadi.")

    logger.warning(
        (
            "camera event parsed: source_event_type=%s normalized_event_type=%s "
            "event_state=%s detection_target=%s picture_trans_type=%s picture_count=%s "
            "ip=%s mac=%s channel=%s"
        ),
        event_type,
        "human",
        event_state or None,
        detection_target or None,
        picture_trans_type,
        picture_count,
        (root.findtext("ipAddress") or "").strip() or None,
        (root.findtext("macAddress") or "").strip() or None,
        (root.findtext("channelID") or "1").strip() or "1",
    )

    return {
        "ip_address": (root.findtext("ipAddress") or "").strip() or None,
        "mac_address": (root.findtext("macAddress") or "").strip() or None,
        "channel_id": int((root.findtext("channelID") or "1").strip() or "1"),
        "timestamp": _parse_event_timestamp((root.findtext("dateTime") or "").strip()),
        "event_type": "human",
        "source_event_type": event_type,
        "event_state": event_state or None,
        "detection_target": detection_target or None,
        "picture_trans_type": picture_trans_type,
        "picture_count": picture_count,
        "channel_name": (root.findtext("channelName") or "").strip() or None,
        "raw_xml": xml_payload,
    }


def resolve_camera_device(*, ip_address=None, mac_address=None):
    if mac_address:
        camera = CameraDevice.objects.filter(mac_address__iexact=mac_address).first()
        if camera:
            return camera

    if ip_address:
        return CameraDevice.objects.filter(ipv4_address=ip_address).first()
    return None


def create_real_human_detection_event(*, xml_source, image_file=None):
    parsed_event = parse_human_detection_event(xml_source)
    if image_file is None:
        logger.warning(
            (
                "camera event skipped without image: source_event_type=%s "
                "picture_trans_type=%s picture_count=%s"
            ),
            parsed_event["source_event_type"],
            parsed_event["picture_trans_type"],
            parsed_event["picture_count"],
        )
        raise CameraEventSkipError("Faqat rasm bilan kelgan human event saqlanadi.")
    image_content = image_file.read()
    if hasattr(image_file, "seek"):
        image_file.seek(0)
    if not image_content:
        logger.warning(
            "camera event image file is empty before create: file_name=%s",
            getattr(image_file, "name", None),
        )
        raise CameraEventSkipError("Faqat yaroqli rasm bilan kelgan human event saqlanadi.")
    hint = getattr(image_file, "name", "") or "camera-event.jpg"
    try:
        jpeg_file = raw_bytes_to_jpeg_content(image_content, original_name=hint)
    except ValueError as exc:
        logger.warning(
            "camera event image decode failed before create: file_name=%s content_type=%s size=%s",
            getattr(image_file, "name", None),
            getattr(image_file, "content_type", None),
            len(image_content),
        )
        raise CameraEventSkipError(
            "Faqat yaroqli rasm bilan kelgan human event saqlanadi."
        ) from exc
    camera = resolve_camera_device(
        ip_address=parsed_event["ip_address"],
        mac_address=parsed_event["mac_address"],
    )
    logger.warning(
        "camera event resolved device: ip=%s mac=%s camera_id=%s camera_name=%s",
        parsed_event["ip_address"],
        parsed_event["mac_address"],
        getattr(camera, "id", None),
        getattr(camera, "name", None),
    )

    camera_label = (
        camera.name
        if camera is not None
        else parsed_event["channel_name"] or parsed_event["ip_address"] or _("Noma'lum kamera")
    )
    event_name = _("Odam aniqlandi")
    description = _("%(camera)s kamerasi odam aniqladi.") % {"camera": camera_label}

    event = HumanDetectionEvent.objects.create(
        name=event_name,
        description=description,
        camera_device=camera,
        timestamp=parsed_event["timestamp"],
        event_type=parsed_event["event_type"],
        is_simulated=False,
    )
    logger.warning(
        "camera event created: event_id=%s event_type=%s source_event_type=%s has_image_input=%s",
        event.id,
        parsed_event["event_type"],
        parsed_event["source_event_type"],
        True,
    )

    event.image.save(jpeg_file.name, jpeg_file, save=False)
    event.save(update_fields=["image", "updated_at"])
    logger.warning(
        "camera event image saved: event_id=%s stored_name=%s bytes=%s",
        event.id,
        event.image.name,
        len(image_content),
    )
    return event


def get_or_create_fake_detection_periodic_task():
    interval, _created = IntervalSchedule.objects.get_or_create(
        every=_env_int("FAKE_HUMAN_DETECTION_INTERVAL_SECONDS", 5),
        period=IntervalSchedule.SECONDS,
    )
    task, _created = PeriodicTask.objects.get_or_create(
        name=FAKE_HUMAN_DETECTION_TASK_NAME,
        defaults={
            "task": "apps.cameras.tasks.generate_fake_human_detection_event_task",
            "interval": interval,
            "enabled": _env_flag("ENABLE_FAKE_HUMAN_DETECTION", default=True),
            "kwargs": "{}",
            "description": "Generate temporary fake motion events for mobile notifications.",
        },
    )
    if task.interval_id != interval.id:
        task.interval = interval
        task.save(update_fields=["interval"])
    desired_enabled = _env_flag("ENABLE_FAKE_HUMAN_DETECTION", default=True)
    if task.enabled != desired_enabled:
        task.enabled = desired_enabled
        task.save(update_fields=["enabled"])
    return task


def is_fake_detection_generator_enabled() -> bool:
    return get_or_create_fake_detection_periodic_task().enabled


def set_fake_detection_generator_enabled(enabled: bool):
    task = get_or_create_fake_detection_periodic_task()
    if task.enabled != enabled:
        task.enabled = enabled
        task.save(update_fields=["enabled"])
    return task


def build_next_simulated_event_at(*, now=None):
    now = now or timezone.now()
    return now + timedelta(seconds=_random_delay_seconds())


def seed_camera_devices():
    created_or_updated_ids: list[int] = []
    for index, ip_address in enumerate(FAKE_CAMERA_IPS, start=1):
        camera, _created = CameraDevice.objects.update_or_create(
            ipv4_address=ip_address,
            defaults={
                "name": _("Kamera %(number)s") % {"number": index},
                "port": 80,
                "is_active": True,
                "is_simulated": True,
            },
        )
        created_or_updated_ids.append(camera.id)
    return created_or_updated_ids


def ensure_fake_camera_devices_seeded():
    existing_ips = set(
        CameraDevice.objects.filter(ipv4_address__in=FAKE_CAMERA_IPS).values_list(
            "ipv4_address",
            flat=True,
        )
    )
    if len(existing_ips) == len(FAKE_CAMERA_IPS):
        return []
    return seed_camera_devices()


def initialize_camera_schedules(*, now=None):
    now = now or timezone.now()
    cameras = CameraDevice.objects.filter(is_active=True, is_simulated=True)
    updated_ids = []
    for camera in cameras:
        if camera.next_simulated_event_at is not None:
            continue
        camera.next_simulated_event_at = build_next_simulated_event_at(now=now)
        camera.save(update_fields=["next_simulated_event_at", "updated_at"])
        updated_ids.append(camera.id)
    return updated_ids


@transaction.atomic
def generate_fake_human_detection_event(*, now=None):
    if not _env_flag("ENABLE_FAKE_HUMAN_DETECTION", default=True):
        return None

    now = now or timezone.now()
    ensure_fake_camera_devices_seeded()
    initialize_camera_schedules(now=now)

    due_cameras = list(
        CameraDevice.objects.filter(
            is_active=True,
            is_simulated=True,
            next_simulated_event_at__lte=now,
        )
    )
    if not due_cameras:
        return None

    camera = random.choice(due_cameras)
    event = HumanDetectionEvent.objects.create(
        name=_("Odam aniqlandi"),
        description=_("%(camera)s kamerasi motion orqali odam aniqladi.") % {"camera": camera.name},
        camera_device=camera,
        timestamp=now,
        event_type="motion",
        is_simulated=True,
    )
    camera.next_simulated_event_at = build_next_simulated_event_at(now=now)
    camera.save(update_fields=["next_simulated_event_at", "updated_at"])
    return event


def get_unread_detection_events(*, limit=20, is_simulated=None, unread_only=True):
    queryset = HumanDetectionEvent.objects.select_related("camera_device")
    if unread_only:
        queryset = queryset.filter(is_read=False)
    if is_simulated is not None:
        queryset = queryset.filter(is_simulated=is_simulated)
    return queryset.order_by("-timestamp", "-id")[:limit]


@transaction.atomic
def mark_detection_events_as_notified(events, *, notified_at=None):
    notified_at = notified_at or timezone.now()
    event_ids = [event.id for event in events]
    if not event_ids:
        return 0
    return HumanDetectionEvent.objects.filter(id__in=event_ids).update(
        is_read=True,
        notified_at=notified_at,
    )
