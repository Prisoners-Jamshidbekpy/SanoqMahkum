from datetime import date

from rest_framework.test import APITestCase

from apps.base.choices import Gender
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.employes.choices import EmployeTitle, Role
from apps.employes.models import Employe
from apps.prisoners.models import Prisoner, PrisonerStatus


class InspectorApiTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.region = Region._default_manager.create(name="Toshkent mintaqa", unique_id=1)
        self.province = Province._default_manager.create(
            name="Toshkent viloyat",
            unique_id=10,
            region=self.region,
        )
        self.colony = Colony._default_manager.create(
            name="Koloniya 1",
            unique_id=100,
            province=self.province,
        )
        self.other_colony = Colony._default_manager.create(
            name="Koloniya 2",
            unique_id=200,
            province=self.province,
        )
        self.object_type = ObjectType._default_manager.create(name="Zavod")
        self.object_one = Object._default_manager.create(
            name="Obyekt 1",
            unique_id=1001,
            capacity=100,
            colony=self.colony,
            object_type=self.object_type,
        )
        self.object_two = Object._default_manager.create(
            name="Obyekt 2",
            unique_id=1002,
            capacity=80,
            colony=self.colony,
            object_type=self.object_type,
        )
        self.other_object = Object._default_manager.create(
            name="Begona obyekt",
            unique_id=2001,
            capacity=60,
            colony=self.other_colony,
            object_type=self.object_type,
        )
        self.status = PrisonerStatus._default_manager.create(name="Faol")
        self.user = Employe.objects.create_user(
            phone="+998901112233",
            password="secret123",
            first_name="Ali",
            last_name="Valiyev",
            father_name="Vali o'g'li",
            full_name="Ali Valiyev",
            gender=Gender.MALE,
            role=Role.MANZIL_KOLONIYA,
            division="Nazoratchi",
            position="Bosh inspektor",
            title=EmployeTitle.SERJANT,
            region=self.region,
            province=self.province,
            colony=self.colony,
        )
        self.prisoner_one = self._create_prisoner("Mahkum 1", self.object_one, "+998900000001")
        self.prisoner_two = self._create_prisoner("Mahkum 2", self.object_two, "+998900000002")
        self.prisoner_three = self._create_prisoner("Mahkum 3", self.other_object, "+998900000003")

    def _create_prisoner(self, full_name, place_object, phone):
        parts = full_name.split()
        return Prisoner.objects.create(
            first_name=parts[0],
            last_name=parts[-1],
            father_name="Testovich",
            full_name=full_name,
            gender=Gender.MALE,
            phone=phone,
            date_of_sentencing=date(2024, 1, 1),
            region=place_object.colony.province.region,
            province=place_object.colony.province,
            colony=place_object.colony,
            place_object=place_object,
            status=self.status,
        )

    def test_login_returns_available_roles_and_objects(self):
        response = self.client.post(
            "/uz/api/v1/inspektor/login/",
            {"phone": self.user.phone, "password": "secret123"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["session"]["actual_role"]["value"], Role.MANZIL_KOLONIYA)
        self.assertEqual(
            [item["value"] for item in response.data["session"]["available_roles"]],
            [Role.MANZIL_KOLONIYA, Role.INSPEKTOR],
        )
        self.assertEqual(len(response.data["session"]["available_objects"]), 2)

    def test_selecting_inspector_object_filters_prisoner_list(self):
        self.client.force_authenticate(self.user)

        role_response = self.client.post(
            "/uz/api/v1/inspektor/select-role/",
            {"selected_role": Role.INSPEKTOR},
            format="json",
        )
        self.assertEqual(role_response.status_code, 200)
        self.assertFalse(role_response.data["mode_ready"])

        object_response = self.client.post(
            "/uz/api/v1/inspektor/select-object/",
            {"selected_object_id": self.object_one.id},
            format="json",
        )
        self.assertEqual(object_response.status_code, 200)
        self.assertTrue(object_response.data["mode_ready"])
        self.assertEqual(object_response.data["selected_object"]["id"], self.object_one.id)

        prisoner_response = self.client.get("/uz/api/v1/inspektor/prisoners/")
        self.assertEqual(prisoner_response.status_code, 200)
        result_ids = [item["id"] for item in prisoner_response.data["results"]]
        self.assertEqual(result_ids, [self.prisoner_one.id])

    def test_manzil_role_exposes_all_colony_objects(self):
        self.client.force_authenticate(self.user)
        self.client.post(
            "/uz/api/v1/inspektor/select-role/",
            {"selected_role": Role.MANZIL_KOLONIYA},
            format="json",
        )

        response = self.client.get("/uz/api/v1/inspektor/common/colony/")
        self.assertEqual(response.status_code, 200)
        object_ids = [item["id"] for item in response.data["objects"]]
        self.assertEqual(object_ids, [self.object_one.id, self.object_two.id])

    def test_select_object_rejects_foreign_colony_object(self):
        self.client.force_authenticate(self.user)
        self.client.post(
            "/uz/api/v1/inspektor/select-role/",
            {"selected_role": Role.INSPEKTOR},
            format="json",
        )

        response = self.client.post(
            "/uz/api/v1/inspektor/select-object/",
            {"selected_object_id": self.other_object.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("selected_object_id", response.data)

    def test_camera_events_requires_session_role(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/uz/api/v1/inspektor/cameras/events/")
        self.assertEqual(response.status_code, 400)
        self.assertIn("selected_role", response.data)

    def test_camera_events_manzil_session_returns_ok(self):
        self.client.force_authenticate(self.user)
        self.client.post(
            "/uz/api/v1/inspektor/select-role/",
            {"selected_role": Role.MANZIL_KOLONIYA},
            format="json",
        )
        response = self.client.get("/uz/api/v1/inspektor/cameras/events/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("results", response.data)

    def test_camera_devices_list_requires_session(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/uz/api/v1/inspektor/cameras/devices/")
        self.assertEqual(response.status_code, 400)
