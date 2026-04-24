import json

from django.db import migrations


SYNC_TASK_NAME = "Attendance: sync session statuses"
CLOSE_TASK_NAME = "Attendance: close finished sessions"


def seed_periodic_tasks(apps, schema_editor):
    IntervalSchedule = apps.get_model("django_celery_beat", "IntervalSchedule")
    PeriodicTask = apps.get_model("django_celery_beat", "PeriodicTask")

    every_minute, _ = IntervalSchedule.objects.get_or_create(
        every=1,
        period="minutes",
    )

    PeriodicTask.objects.update_or_create(
        name=SYNC_TASK_NAME,
        defaults={
            "task": "apps.attendance.tasks.sync_attendance_windows_task",
            "interval": every_minute,
            "enabled": True,
            "kwargs": json.dumps({}),
            "description": "Keep attendance session statuses in sync with current time.",
        },
    )
    PeriodicTask.objects.update_or_create(
        name=CLOSE_TASK_NAME,
        defaults={
            "task": "apps.attendance.tasks.close_finished_attendance_windows_task",
            "interval": every_minute,
            "enabled": True,
            "kwargs": json.dumps({}),
            "description": "Create missed attendance records after session windows finish.",
        },
    )


def remove_periodic_tasks(apps, schema_editor):
    PeriodicTask = apps.get_model("django_celery_beat", "PeriodicTask")
    PeriodicTask.objects.filter(name__in=[SYNC_TASK_NAME, CLOSE_TASK_NAME]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("django_celery_beat", "0019_alter_periodictasks_options"),
        ("attendance", "0003_attendancerecord_note_ru_attendancerecord_note_uz_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_periodic_tasks, remove_periodic_tasks),
    ]
