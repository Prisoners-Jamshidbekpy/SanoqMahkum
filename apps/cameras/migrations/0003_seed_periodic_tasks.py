import json

from django.db import migrations

TASK_NAME = "Cameras: generate fake human detection events"


def seed_periodic_task(apps, schema_editor):
    IntervalSchedule = apps.get_model("django_celery_beat", "IntervalSchedule")
    PeriodicTask = apps.get_model("django_celery_beat", "PeriodicTask")

    every_five_seconds, _ = IntervalSchedule.objects.get_or_create(
        every=5,
        period="seconds",
    )
    PeriodicTask.objects.update_or_create(
        name=TASK_NAME,
        defaults={
            "task": "apps.cameras.tasks.generate_fake_human_detection_event_task",
            "interval": every_five_seconds,
            "enabled": True,
            "kwargs": json.dumps({}),
            "description": "Generate temporary fake motion events for mobile notifications.",
        },
    )


def remove_periodic_task(apps, schema_editor):
    PeriodicTask = apps.get_model("django_celery_beat", "PeriodicTask")
    PeriodicTask.objects.filter(name=TASK_NAME).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("cameras", "0002_seed_camera_devices"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]

    operations = [
        migrations.RunPython(seed_periodic_task, remove_periodic_task),
    ]
