from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django_celery_beat.models import PeriodicTask

from .models import CameraDevice, HumanDetectionEvent
from .services import (
    FAKE_CAMERA_IPS,
    FAKE_HUMAN_DETECTION_TASK_NAME,
    generate_fake_human_detection_event,
    seed_camera_devices,
)


class CameraSimulationTests(TestCase):
    def test_seed_camera_devices_creates_expected_ip_list(self):
        seed_camera_devices()

        self.assertEqual(CameraDevice.objects.count(), len(FAKE_CAMERA_IPS))
        self.assertEqual(
            set(CameraDevice.objects.values_list("ipv4_address", flat=True)),
            set(FAKE_CAMERA_IPS),
        )

    def test_generate_fake_human_detection_event_creates_motion_event(self):
        seed_camera_devices()
        now = timezone.now()
        CameraDevice.objects.update(next_simulated_event_at=now - timedelta(seconds=1))

        event = generate_fake_human_detection_event(now=now)

        self.assertIsNotNone(event)
        self.assertEqual(HumanDetectionEvent.objects.count(), 1)
        self.assertEqual(event.event_type, "motion")
        self.assertTrue(event.is_simulated)
        self.assertIn(event.camera_device.ipv4_address, FAKE_CAMERA_IPS)
        event.camera_device.refresh_from_db()
        self.assertGreater(event.camera_device.next_simulated_event_at, now)


class CameraNotificationAPITests(TestCase):
    def test_unread_events_endpoint_returns_and_marks_events(self):
        camera = CameraDevice.objects.create(
            name="Kamera API",
            ipv4_address="192.168.100.10",
            port=80,
        )
        event = HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Odam aniqlandi",
            description="Test notify",
            event_type="motion",
            is_simulated=True,
        )

        response = self.client.get(reverse("camera-human-detection-unread"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["items"][0]["id"], event.id)
        event.refresh_from_db()
        self.assertTrue(event.is_read)
        self.assertIsNotNone(event.notified_at)


class CameraAdminToggleTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            phone="+998900001111",
            password="secret123",
            full_name="Camera Admin",
        )
        self.client.force_login(self.admin_user)

    def test_human_detection_admin_shows_toggle_button(self):
        response = self.client.get(reverse("admin:cameras_humandetectionevent_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Generatorni")

    def test_human_detection_admin_toggle_changes_periodic_task_state(self):
        periodic_task = PeriodicTask.objects.get(name=FAKE_HUMAN_DETECTION_TASK_NAME)
        initial_state = periodic_task.enabled

        response = self.client.get(
            reverse("admin:cameras_humandetectionevent_toggle_generator"),
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        periodic_task.refresh_from_db()
        self.assertEqual(periodic_task.enabled, (not initial_state))
