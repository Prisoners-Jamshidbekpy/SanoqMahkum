from celery import shared_task

from .services import (
    close_finished_sessions,
    generate_daily_attendance_occurrences,
    process_faceid_event,
    sync_attendance_windows,
)


@shared_task
def generate_daily_attendance_occurrences_task():
    return generate_daily_attendance_occurrences()


@shared_task
def sync_attendance_windows_task():
    sync_attendance_windows()


@shared_task
def close_finished_attendance_windows_task():
    return close_finished_sessions()


@shared_task
def process_faceid_event_task(payload):
    event = process_faceid_event(payload)
    return event.id
