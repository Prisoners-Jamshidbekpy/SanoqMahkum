from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import AttendancePrisoner
from .services import sync_attendance_object_occurrences


@receiver(post_save, sender=AttendancePrisoner)
def sync_attendance_on_assignment_save(sender, instance, **kwargs):
    transaction.on_commit(lambda: sync_attendance_object_occurrences(instance.attendance_object_id))
