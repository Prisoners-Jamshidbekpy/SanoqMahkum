from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import CameraDevice, HumanDetectionEvent
from .services import FAKE_CAMERA_IPS, generate_fake_human_detection_event, seed_camera_devices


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
