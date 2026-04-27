from __future__ import annotations

import random
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django_celery_beat.models import IntervalSchedule, PeriodicTask

from .models import CameraDevice, HumanDetectionEvent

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


def _random_delay_seconds() -> int:
    return random.randint(5, 15)


def get_or_create_fake_detection_periodic_task():
    interval, _created = IntervalSchedule.objects.get_or_create(
        every=5,
        period=IntervalSchedule.SECONDS,
    )
    task, _created = PeriodicTask.objects.get_or_create(
        name=FAKE_HUMAN_DETECTION_TASK_NAME,
        defaults={
            "task": "apps.cameras.tasks.generate_fake_human_detection_event_task",
            "interval": interval,
            "enabled": True,
            "kwargs": "{}",
            "description": "Generate temporary fake motion events for mobile notifications.",
        },
    )
    if task.interval_id != interval.id:
        task.interval = interval
        task.save(update_fields=["interval"])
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
    now = now or timezone.now()
    seed_camera_devices()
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


def get_unread_detection_events(*, limit=20):
    return (
        HumanDetectionEvent.objects.select_related("camera_device")
        .filter(is_read=False)
        .order_by("-timestamp", "-id")[:limit]
    )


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
