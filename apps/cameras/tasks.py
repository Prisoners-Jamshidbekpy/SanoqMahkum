from celery import shared_task

from .services import generate_fake_human_detection_event, seed_camera_devices


@shared_task
def seed_camera_devices_task():
    return seed_camera_devices()


@shared_task
def generate_fake_human_detection_event_task():
    event = generate_fake_human_detection_event()
    return event.id if event is not None else None
