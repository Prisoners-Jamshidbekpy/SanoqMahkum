from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.prisoners.models import Prisoner

from .models import AttendanceObject
from .services import sync_attendance_object_occurrences


@receiver(post_save, sender=AttendanceObject)
def sync_today_object_occurrences(sender, instance, **kwargs):
    transaction.on_commit(lambda: sync_attendance_object_occurrences(instance.id))


@receiver(post_save, sender=Prisoner)
def sync_prisoner_scope_changes(sender, instance, **kwargs):
    attendance_object_ids = list(
        AttendanceObject.objects.filter(
            is_active=True,
            region=instance.region,
            colony=instance.colony,
            object=instance.place_object,
        ).values_list("id", flat=True)
    )
    for attendance_object_id in attendance_object_ids:
        transaction.on_commit(
            lambda object_id=attendance_object_id: sync_attendance_object_occurrences(object_id)
        )
