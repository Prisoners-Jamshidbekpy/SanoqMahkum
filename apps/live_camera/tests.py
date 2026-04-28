from datetime import date
from unittest.mock import Mock, patch

from rest_framework.test import APITestCase

from apps.base.choices import Gender
from apps.cameras.models import CameraDevice
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.employes.choices import EmployeTitle, Role
from apps.employes.models import Employe


class LiveCameraAPITests(APITestCase):
    def setUp(self):
        super().setUp()
        self.region = Region._default_manager.create(name="Mintaqa 1", unique_id=1)
        self.other_region = Region._default_manager.create(name="Mintaqa 2", unique_id=2)
        self.province = Province._default_manager.create(
            name="Viloyat 1",
            unique_id=10,
            region=self.region,
        )
        self.other_province = Province._default_manager.create(
            name="Viloyat 2",
            unique_id=20,
            region=self.other_region,
        )
        self.colony = Colony._default_manager.create(
            name="Koloniya 1",
            unique_id=100,
            province=self.province,
        )
        self.other_colony = Colony._default_manager.create(
            name="Koloniya 2",
            unique_id=200,
            province=self.other_province,
        )
        self.object_type = ObjectType._default_manager.create(name="Tur 1")
        self.object_one = Object._default_manager.create(
            name="Object 1",
            unique_id=1001,
            capacity=50,
            colony=self.colony,
            object_type=self.object_type,
        )
        self.object_two = Object._default_manager.create(
            name="Object 2",
            unique_id=1002,
            capacity=60,
            colony=self.colony,
            object_type=self.object_type,
        )
        self.other_object = Object._default_manager.create(
            name="Other object",
            unique_id=2001,
            capacity=70,
            colony=self.other_colony,
            object_type=self.object_type,
        )
        self.camera_one = CameraDevice.objects.create(
            object=self.object_one,
            name="Cam 1",
            ipv4_address="10.10.10.11",
            port=554,
            is_active=True,
            is_simulated=False,
        )
        self.camera_two = CameraDevice.objects.create(
            object=self.object_two,
            name="Cam 2",
            ipv4_address="10.10.10.12",
            port=554,
            is_active=True,
            is_simulated=False,
        )
        self.camera_other = CameraDevice.objects.create(
            object=self.other_object,
            name="Cam 3",
            ipv4_address="10.10.20.10",
            port=554,
            is_active=True,
            is_simulated=False,
        )
        self.inspektor = self._create_user(
            phone="+998900000101",
            role=Role.INSPEKTOR,
            colony=self.colony,
            object=self.object_one,
            region=self.region,
            province=self.province,
        )
        self.mintaqa_admin = self._create_user(
            phone="+998900000102",
            role=Role.MINTAQA_ADMIN,
            region=self.region,
            province=self.province,
        )
        self.guin = self._create_user(
            phone="+998900000103",
            role=Role.GUIN,
        )

    def _create_user(self, *, phone, role, region=None, province=None, colony=None, object=None):
        return Employe.objects.create_user(
            phone=phone,
            password="secret123",
            first_name="Test",
            last_name="User",
            father_name="Testovich",
            full_name=f"{role} User",
            gender=Gender.MALE,
            role=role,
            division="Division",
            position="Position",
            title=EmployeTitle.SERJANT,
            birth_date=date(1990, 1, 1),
            region=region,
            province=province,
            colony=colony,
            object=object,
        )

    def test_object_camera_endpoint_returns_only_object_cameras(self):
        self.client.force_authenticate(self.inspektor)

        response = self.client.get("/uz/api/v1/live-camera/object-cameras/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["items"][0]["id"], self.camera_one.id)

    def test_mintaqa_camera_endpoint_returns_region_cameras(self):
        self.client.force_authenticate(self.mintaqa_admin)

        response = self.client.get("/uz/api/v1/live-camera/mintaqa-cameras/")

        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.json()["items"]]
        self.assertEqual(ids, [self.camera_one.id, self.camera_two.id])

    def test_guin_camera_endpoint_returns_all_cameras(self):
        self.client.force_authenticate(self.guin)

        response = self.client.get("/uz/api/v1/live-camera/guin-cameras/")

        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.json()["items"]]
        self.assertIn(self.camera_one.id, ids)
        self.assertIn(self.camera_two.id, ids)
        self.assertIn(self.camera_other.id, ids)

    @patch(
        "apps.live_camera.services.LIVE_CAMERA_SERVICE_URL", "http://stream-service.example/resolve"
    )
    @patch("apps.live_camera.services.requests.post")
    def test_stream_url_endpoint_returns_service_url(self, mocked_post):
        mocked_response = Mock()
        mocked_response.raise_for_status.return_value = None
        mocked_response.json.return_value = {"url": "webrtc://camera-stream"}
        mocked_post.return_value = mocked_response

        self.client.force_authenticate(self.inspektor)
        response = self.client.get(
            f"/uz/api/v1/live-camera/cameras/{self.camera_one.id}/stream-url/?client_id=test-client-1"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["client_id"], "test-client-1")
        self.assertEqual(response.json()["live_url"], "webrtc://camera-stream")
        mocked_post.assert_called_once()
        self.assertEqual(
            mocked_post.call_args.kwargs["json"],
            {
                "camera_ip": self.camera_one.ipv4_address,
                "client_id": "test-client-1",
            },
        )

    def test_stream_url_endpoint_requires_client_id(self):
        self.client.force_authenticate(self.inspektor)

        response = self.client.get(
            f"/uz/api/v1/live-camera/cameras/{self.camera_one.id}/stream-url/"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("client_id", response.json())

    def test_stream_url_endpoint_rejects_foreign_camera(self):
        self.client.force_authenticate(self.inspektor)

        response = self.client.get(
            f"/uz/api/v1/live-camera/cameras/{self.camera_other.id}/stream-url/?client_id=test-client-1"
        )

        self.assertEqual(response.status_code, 403)

    @patch(
        "apps.live_camera.services.LIVE_STOP_CAMERA_SERVICE_URL",
        "http://stream-service.example/stop",
    )
    @patch("apps.live_camera.services.requests.post")
    def test_stop_stream_endpoint_posts_client_id_to_service(self, mocked_post):
        mocked_response = Mock()
        mocked_response.raise_for_status.return_value = None
        mocked_response.json.return_value = {"success": True}
        mocked_post.return_value = mocked_response

        self.client.force_authenticate(self.inspektor)
        response = self.client.post(
            "/uz/api/v1/live-camera/stop-stream/",
            {"client_id": "test-client-1"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["client_id"], "test-client-1")
        self.assertEqual(response.json()["service_response"], {"success": True})
        self.assertEqual(
            mocked_post.call_args.kwargs["json"],
            {
                "client_id": "test-client-1",
            },
        )

    def test_stop_stream_endpoint_requires_client_id(self):
        self.client.force_authenticate(self.inspektor)

        response = self.client.post("/uz/api/v1/live-camera/stop-stream/", {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("client_id", response.json())
