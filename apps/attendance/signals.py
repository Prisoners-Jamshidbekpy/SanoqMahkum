from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from apps.prisoners.models import Prisoner

from .models import AttendancePrisoner
from .services import sync_attendance_object_occurrences


def _sync_attendance_objects(attendance_object_ids):
    for attendance_object_id in attendance_object_ids:
        sync_attendance_object_occurrences(attendance_object_id)


@receiver(post_save, sender=AttendancePrisoner)
def sync_attendance_on_assignment_save(sender, instance, **kwargs):
    transaction.on_commit(lambda: sync_attendance_object_occurrences(instance.attendance_object_id))


@receiver(post_save, sender=Prisoner)
def sync_assignment_face_identifier(sender, instance, **kwargs):
    attendance_object_ids = list(
        AttendancePrisoner.objects.filter(prisoner=instance).values_list(
            "attendance_object_id",
            flat=True,
        )
    )
    AttendancePrisoner.objects.filter(prisoner=instance).exclude(
        faceid_identifier=instance.face_employee_no
    ).update(
        faceid_identifier=instance.face_employee_no,
        updated_at=timezone.now(),
    )
    if attendance_object_ids:
        transaction.on_commit(lambda: _sync_attendance_objects(attendance_object_ids))
