from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django_celery_beat.models import PeriodicTask
from PIL import Image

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

    def test_unread_events_endpoint_returns_only_simulated_events(self):
        camera = CameraDevice.objects.create(
            name="Kamera API",
            ipv4_address="192.168.100.11",
            port=80,
        )
        HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Fake event",
            event_type="motion",
            is_simulated=True,
        )
        HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Real event",
            event_type="human",
            is_simulated=False,
        )

        response = self.client.get(reverse("camera-human-detection-unread"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["items"][0]["name"], "Fake event")

    def test_real_unread_events_endpoint_returns_only_real_events(self):
        camera = CameraDevice.objects.create(
            name="Kamera API",
            ipv4_address="192.168.100.12",
            port=80,
        )
        HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Fake event",
            event_type="motion",
            is_simulated=True,
        )
        real_event = HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Real event",
            event_type="human",
            is_simulated=False,
        )

        response = self.client.get(reverse("camera-human-detection-real-unread"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["items"][0]["id"], real_event.id)
        real_event.refresh_from_db()
        self.assertTrue(real_event.is_read)

    def test_real_unread_include_read_returns_read_and_unread(self):
        camera = CameraDevice.objects.create(
            name="Kamera API",
            ipv4_address="192.168.100.13",
            port=80,
        )
        now = timezone.now()
        read_event = HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Old real",
            event_type="human",
            is_simulated=False,
            is_read=True,
            timestamp=now - timedelta(minutes=5),
        )
        unread_event = HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="New real",
            event_type="human",
            is_simulated=False,
            is_read=False,
            timestamp=now,
        )

        response = self.client.get(
            reverse("camera-human-detection-real-unread"),
            {"mark_read": "0"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 2)
        ids = {item["id"] for item in payload["items"]}
        self.assertEqual(ids, {read_event.id, unread_event.id})
        by_id = {item["id"]: item for item in payload["items"]}
        self.assertTrue(by_id[read_event.id]["is_read"])
        self.assertFalse(by_id[unread_event.id]["is_read"])
        unread_event.refresh_from_db()
        self.assertFalse(unread_event.is_read)

    def test_real_events_stay_visible_after_marked_read(self):
        camera = CameraDevice.objects.create(
            name="Kamera API",
            ipv4_address="192.168.100.14",
            port=80,
        )
        now = timezone.now()
        HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="First",
            event_type="human",
            is_simulated=False,
            is_read=False,
            timestamp=now - timedelta(minutes=1),
        )
        second = HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Second",
            event_type="human",
            is_simulated=False,
            is_read=False,
            timestamp=now,
        )

        r1 = self.client.get(reverse("camera-human-detection-real-unread"))
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()["count"], 2)
        second.refresh_from_db()
        self.assertTrue(second.is_read)

        r2 = self.client.get(reverse("camera-human-detection-real-unread"))
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["count"], 2)

    def test_include_read_zero_returns_only_unread_real_events(self):
        camera = CameraDevice.objects.create(
            name="Kamera API",
            ipv4_address="192.168.100.15",
            port=80,
        )
        now = timezone.now()
        HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Already read",
            event_type="human",
            is_simulated=False,
            is_read=True,
            timestamp=now - timedelta(minutes=1),
        )
        fresh = HumanDetectionEvent.objects.create(
            camera_device=camera,
            name="Unread",
            event_type="human",
            is_simulated=False,
            is_read=False,
            timestamp=now,
        )

        response = self.client.get(
            reverse("camera-human-detection-real-unread"),
            {"include_read": "0", "mark_read": "0"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["items"][0]["id"], fresh.id)


class CameraWebhookAPITests(TestCase):
    def _build_test_image(self, filename="intrusion.jpg"):
        buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(buffer, format="JPEG")
        return SimpleUploadedFile(filename, buffer.getvalue(), content_type="image/jpeg")

    def test_camera_event_webhook_creates_real_event(self):
        with TemporaryDirectory() as temp_dir:
            camera = CameraDevice.objects.create(
                name="Real kamera",
                ipv4_address="10.20.30.40",
                mac_address="aa:bb:cc:dd:ee:ff",
                port=80,
                is_simulated=False,
            )
            xml_payload = """
            <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
                <ipAddress>10.20.30.40</ipAddress>
                <portNo>443</portNo>
                <protocol>HTTPS</protocol>
                <macAddress>aa:bb:cc:dd:ee:ff</macAddress>
                <channelID>1</channelID>
                <dateTime>2026-04-29T10:18:01+08:00</dateTime>
                <eventType>fielddetection</eventType>
                <eventState>active</eventState>
                <DetectionRegionList>
                    <DetectionRegionEntry>
                        <detectionTarget>human</detectionTarget>
                    </DetectionRegionEntry>
                </DetectionRegionList>
                <channelName>Camera 01</channelName>
            </EventNotificationAlert>
            """.strip()

            with self.settings(MEDIA_ROOT=temp_dir):
                response = self.client.post(
                    reverse("camera-event-webhook"),
                    data={
                        "fielddetection": xml_payload,
                        "intrusionImage": self._build_test_image(),
                    },
                )

                self.assertEqual(response.status_code, 201)
                event = HumanDetectionEvent.objects.get()
                self.assertEqual(event.camera_device, camera)
                self.assertFalse(event.is_simulated)
                self.assertEqual(event.event_type, "human")
                self.assertTrue(bool(event.image))
                self.assertTrue(
                    event.image.name.endswith(".jpg"),
                    msg=f"expected .jpg path, got {event.image.name!r}",
                )
                with event.image.open("rb") as f:
                    self.assertEqual(f.read(2), b"\xff\xd8")

    def test_camera_event_webhook_skips_non_human_event(self):
        xml_payload = """
        <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
            <ipAddress>192.168.88.230</ipAddress>
            <macAddress>50:e5:38:d8:b5:b2</macAddress>
            <channelID>1</channelID>
            <dateTime>2026-04-29T10:18:01+08:00</dateTime>
            <eventType>fielddetection</eventType>
            <eventState>active</eventState>
            <DetectionRegionList>
                <DetectionRegionEntry>
                    <detectionTarget>vehicle</detectionTarget>
                </DetectionRegionEntry>
            </DetectionRegionList>
        </EventNotificationAlert>
        """.strip()

        response = self.client.post(
            reverse("camera-event-webhook"),
            data={"fielddetection": xml_payload},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["skipped"])
        self.assertEqual(HumanDetectionEvent.objects.count(), 0)

    def test_camera_event_webhook_accepts_unknown_image_key_as_fallback(self):
        with TemporaryDirectory() as temp_dir:
            camera = CameraDevice.objects.create(
                name="Fallback kamera",
                ipv4_address="10.20.30.41",
                mac_address="aa:bb:cc:dd:ee:11",
                port=80,
                is_simulated=False,
            )
            xml_payload = """
            <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
                <ipAddress>10.20.30.41</ipAddress>
                <portNo>443</portNo>
                <protocol>HTTPS</protocol>
                <macAddress>aa:bb:cc:dd:ee:11</macAddress>
                <channelID>1</channelID>
                <dateTime>2026-04-29T10:18:01+08:00</dateTime>
                <eventType>fielddetection</eventType>
                <eventState>active</eventState>
                <DetectionRegionList>
                    <DetectionRegionEntry>
                        <detectionTarget>human</detectionTarget>
                    </DetectionRegionEntry>
                </DetectionRegionList>
                <channelName>Camera 02</channelName>
            </EventNotificationAlert>
            """.strip()

            with self.settings(MEDIA_ROOT=temp_dir):
                response = self.client.post(
                    reverse("camera-event-webhook"),
                    data={
                        "fielddetection": xml_payload,
                        "alarmPicture": self._build_test_image(),
                    },
                )

            self.assertEqual(response.status_code, 201)
            event = HumanDetectionEvent.objects.get(camera_device=camera)
            self.assertTrue(bool(event.image))

    def test_camera_event_webhook_accepts_xml_as_file_and_second_image_file(self):
        with TemporaryDirectory() as temp_dir:
            camera = CameraDevice.objects.create(
                name="XML file kamera",
                ipv4_address="10.20.30.42",
                mac_address="aa:bb:cc:dd:ee:12",
                port=80,
                is_simulated=False,
            )
            xml_payload = """
            <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
                <ipAddress>10.20.30.42</ipAddress>
                <portNo>443</portNo>
                <protocol>HTTPS</protocol>
                <macAddress>aa:bb:cc:dd:ee:12</macAddress>
                <channelID>1</channelID>
                <dateTime>2026-04-29T10:18:01+08:00</dateTime>
                <eventType>fielddetection</eventType>
                <eventState>active</eventState>
                <DetectionRegionList>
                    <DetectionRegionEntry>
                        <detectionTarget>human</detectionTarget>
                    </DetectionRegionEntry>
                </DetectionRegionList>
                <channelName>Camera 03</channelName>
            </EventNotificationAlert>
            """.strip()

            with self.settings(MEDIA_ROOT=temp_dir):
                response = self.client.post(
                    reverse("camera-event-webhook"),
                    data={
                        "fielddetection": SimpleUploadedFile(
                            "event.xml",
                            xml_payload.encode("utf-8"),
                            content_type="application/xml",
                        ),
                        "alarmPicture": self._build_test_image("snapshot.jpg"),
                    },
                )

            self.assertEqual(response.status_code, 201)
            event = HumanDetectionEvent.objects.get(camera_device=camera)
            self.assertTrue(bool(event.image))

    def test_camera_event_webhook_accepts_unknown_xml_filename_key(self):
        with TemporaryDirectory() as temp_dir:
            camera = CameraDevice.objects.create(
                name="Unknown xml key kamera",
                ipv4_address="10.20.30.44",
                mac_address="aa:bb:cc:dd:ee:14",
                port=80,
                is_simulated=False,
            )
            xml_payload = """
            <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
                <ipAddress>10.20.30.44</ipAddress>
                <portNo>443</portNo>
                <protocol>HTTPS</protocol>
                <macAddress>aa:bb:cc:dd:ee:14</macAddress>
                <channelID>1</channelID>
                <dateTime>2026-04-29T10:18:01+08:00</dateTime>
                <eventType>fielddetection</eventType>
                <eventState>active</eventState>
                <DetectionRegionList>
                    <DetectionRegionEntry>
                        <detectionTarget>human</detectionTarget>
                    </DetectionRegionEntry>
                </DetectionRegionList>
                <channelName>Camera 05</channelName>
            </EventNotificationAlert>
            """.strip()

            with self.settings(MEDIA_ROOT=temp_dir):
                response = self.client.post(
                    reverse("camera-event-webhook"),
                    data={
                        "MoveDetection.xml": SimpleUploadedFile(
                            "MoveDetection.xml",
                            xml_payload.encode("utf-8"),
                            content_type="application/xml",
                        ),
                        "alarmPicture": self._build_test_image("snapshot.jpg"),
                    },
                )

            self.assertEqual(response.status_code, 201)
            event = HumanDetectionEvent.objects.get(camera_device=camera)
            self.assertTrue(bool(event.image))

    def test_camera_event_webhook_accepts_raw_xml_body(self):
        camera = CameraDevice.objects.create(
            name="Raw xml kamera",
            ipv4_address="10.20.30.43",
            mac_address="aa:bb:cc:dd:ee:13",
            port=80,
            is_simulated=False,
        )
        xml_payload = """
        <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
            <ipAddress>10.20.30.43</ipAddress>
            <portNo>443</portNo>
            <protocol>HTTPS</protocol>
            <macAddress>aa:bb:cc:dd:ee:13</macAddress>
            <channelID>1</channelID>
            <dateTime>2026-04-29T10:18:01+08:00</dateTime>
            <eventType>fielddetection</eventType>
            <eventState>active</eventState>
            <DetectionRegionList>
                <DetectionRegionEntry>
                    <detectionTarget>human</detectionTarget>
                </DetectionRegionEntry>
            </DetectionRegionList>
            <channelName>Camera 04</channelName>
        </EventNotificationAlert>
        """.strip()

        response = self.client.generic(
            "POST",
            reverse("camera-event-webhook"),
            data=xml_payload.encode("utf-8"),
            content_type="application/xml",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["skipped"])
        self.assertEqual(HumanDetectionEvent.objects.filter(camera_device=camera).count(), 0)

    def test_camera_event_webhook_skips_vmd_motion_without_image(self):
        camera = CameraDevice.objects.create(
            name="VMD kamera",
            ipv4_address="10.20.30.45",
            mac_address="aa:bb:cc:dd:ee:15",
            port=8222,
            is_simulated=False,
        )
        xml_payload = """
        <?xml version="1.0" encoding="UTF-8"?>
        <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
            <ipAddress>10.20.30.45</ipAddress>
            <portNo>8222</portNo>
            <protocol>HTTP</protocol>
            <macAddress>aa:bb:cc:dd:ee:15</macAddress>
            <channelID>1</channelID>
            <dateTime>2026-05-07T08:39:37+08:00</dateTime>
            <activePostCount>1</activePostCount>
            <eventType>VMD</eventType>
            <eventState>active</eventState>
            <eventDescription>Motion alarm</eventDescription>
            <channelName>Camera 01</channelName>
        </EventNotificationAlert>
        """.strip()

        response = self.client.post(
            reverse("camera-event-webhook"),
            data={
                "MoveDetection.xml": SimpleUploadedFile(
                    "MoveDetection.xml",
                    xml_payload.encode("utf-8"),
                    content_type="application/xml",
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["skipped"])
        self.assertEqual(HumanDetectionEvent.objects.filter(camera_device=camera).count(), 0)

    def test_camera_event_webhook_skips_invalid_image_payload(self):
        camera = CameraDevice.objects.create(
            name="Invalid image kamera",
            ipv4_address="10.20.30.46",
            mac_address="aa:bb:cc:dd:ee:16",
            port=80,
            is_simulated=False,
        )
        xml_payload = """
        <EventNotificationAlert version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">
            <ipAddress>10.20.30.46</ipAddress>
            <portNo>443</portNo>
            <protocol>HTTPS</protocol>
            <macAddress>aa:bb:cc:dd:ee:16</macAddress>
            <channelID>1</channelID>
            <dateTime>2026-04-29T10:18:01+08:00</dateTime>
            <eventType>fielddetection</eventType>
            <eventState>active</eventState>
            <DetectionRegionList>
                <DetectionRegionEntry>
                    <detectionTarget>human</detectionTarget>
                </DetectionRegionEntry>
            </DetectionRegionList>
            <channelName>Camera 06</channelName>
        </EventNotificationAlert>
        """.strip()

        response = self.client.post(
            reverse("camera-event-webhook"),
            data={
                "fielddetection": xml_payload,
                "alarmPicture": SimpleUploadedFile(
                    "broken.jpg",
                    b"not-a-real-image",
                    content_type="image/jpeg",
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["skipped"])
        self.assertEqual(HumanDetectionEvent.objects.filter(camera_device=camera).count(), 0)


class HumanDetectionEventImageFormatTests(TestCase):
    def test_save_normalizes_png_upload_to_jpeg_file_and_magic_bytes(self):
        with TemporaryDirectory() as temp_dir, self.settings(MEDIA_ROOT=temp_dir):
            camera = CameraDevice.objects.create(
                name="Fmt kamera",
                ipv4_address="192.168.55.60",
                port=80,
            )
            png_buf = BytesIO()
            Image.new("RGB", (8, 8), color=(0, 120, 200)).save(png_buf, format="PNG")
            upload = SimpleUploadedFile(
                "hikvision_snippet",
                png_buf.getvalue(),
                content_type="image/png",
            )
            event = HumanDetectionEvent(
                camera_device=camera,
                name="Format test",
                event_type="human",
                is_simulated=False,
                image=upload,
            )
            event.save()

            event.refresh_from_db()
            self.assertTrue(event.image.name.endswith(".jpg"))
            with event.image.open("rb") as f:
                self.assertEqual(f.read(3), b"\xff\xd8\xff")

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
        self.assertContains(response, "toggle-generator")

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
