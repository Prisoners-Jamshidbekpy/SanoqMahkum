from datetime import date, datetime, time, timedelta
from types import SimpleNamespace
from typing import ClassVar
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from kombu.exceptions import OperationalError
from rest_framework.test import APIClient

from apps.attendance.choices import (
    AttendanceRecordStatus,
    AttendanceSessionStatus,
    AttendanceTimeType,
)
from apps.attendance.dashboard_services import (
    get_object_level_dashboard,
    get_prisoner_level_dashboard,
)
from apps.attendance.models import (
    AttendanceObject,
    AttendanceObjectRecord,
    AttendanceObjectTimeSlot,
    AttendancePrisoner,
    AttendanceRecord,
    AttendenceTimeSlot,
    FaceIDDevice,
)
from apps.attendance.services import (
    assign_object_prisoners_from_placement,
    close_finished_sessions,
    extract_event_fields,
    generate_daily_attendance_occurrences,
    is_successful_face_event,
    process_faceid_event,
)
from apps.base.choices import Gender
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.employes.choices import EmployeTitle, Role
from apps.prisoners.models import Prisoner


class FaceIDEventServiceTests(SimpleTestCase):
    databases: ClassVar[set[str]] = {"default"}

    def test_successful_face_event_is_accepted(self):
        payload = {
            "dateTime": "2026-04-23T20:00:00+05:00",
            "eventType": "AccessControllerEvent",
            "eventState": "active",
            "AccessControllerEvent": {
                "majorEventType": 5,
                "subEventType": 76,
                "serialNo": 1001,
                "verifyNo": 501,
                "employeeNoString": "P-100",
                "name": "Test Person",
                "currentVerifyMode": "faceOrFpOrCardOrPw",
                "statusValue": 0,
            },
        }

        accepted, reason = is_successful_face_event(payload)
        details = extract_event_fields(payload)

        self.assertTrue(accepted)
        self.assertEqual(reason, "")
        self.assertEqual(details.employee_no, "P-100")
        self.assertEqual(details.sub_event_type, 76)

    @patch("apps.attendance.api.v1.webhook.should_enqueue_payload")
    @patch("apps.attendance.api.v1.webhook.process_faceid_event_task.delay")
    def test_faceid_webhook_returns_503_when_broker_is_unavailable(
        self,
        delay_mock,
        should_enqueue_mock,
    ):
        delay_mock.side_effect = OperationalError("broker down")
        should_enqueue_mock.return_value = (True, "", SimpleNamespace(employee_no="P-100"))
        payload = {
            "dateTime": "2026-04-23T20:00:00+05:00",
            "eventType": "AccessControllerEvent",
            "eventState": "active",
            "ipAddress": "10.0.0.10",
            "channelID": 1,
            "AccessControllerEvent": {
                "majorEventType": 5,
                "subEventType": 76,
                "serialNo": 1001,
                "verifyNo": 501,
                "employeeNoString": "P-100",
                "name": "Test Person",
                "currentVerifyMode": "faceOrFpOrCardOrPw",
                "statusValue": 0,
            },
        }

        response = self.client.post(
            reverse("attendance-faceid-events"),
            data=payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "BROKER_UNAVAILABLE")
        self.assertFalse(response.json()["queued"])
        self.assertEqual(response.json()["employee_no"], "P-100")


class AttendanceFlowTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.region = Region.objects.create(name="Toshkent", unique_id=1)
        self.province = Province.objects.create(name="Yunusobod", region=self.region, unique_id=11)
        self.colony = Colony._default_manager.create(
            name="Koloniya-1",
            province=self.province,
            unique_id=111,
        )
        self.object_type = ObjectType._default_manager.create(name="Ish sexi")
        self.place_object = Object._default_manager.create(
            name="Sex-1",
            colony=self.colony,
            object_type=self.object_type,
            capacity=100,
            unique_id=1111,
        )
        self.attendance_object = AttendanceObject.objects.create(
            region=self.region,
            colony=self.colony,
            object=self.place_object,
            name="Sex-1 yo'qlamasi",
        )
        self.slot = AttendenceTimeSlot.objects.create(
            time_type=AttendanceTimeType.DAY,
            start_time=time(8, 0),
            during_time=timedelta(minutes=30),
        )
        AttendanceObjectTimeSlot.objects.create(
            attendance_object=self.attendance_object,
            time_slot=self.slot,
        )
        self.prisoner = Prisoner.objects.create(
            first_name="Ali",
            last_name="Valiyev",
            father_name="Karimovich",
            full_name="Ali Valiyev Karimovich",
            gender=Gender.MALE,
            birth_date=date(1995, 1, 1),
            date_of_sentencing=date(2024, 1, 1),
            region=self.region,
            province=self.province,
            colony=self.colony,
            place_object=self.place_object,
            phone="+998900000001",
            face_employee_no="P-100",
        )
        self.device = FaceIDDevice.objects.create(
            region=self.region,
            colony=self.colony,
            object=self.place_object,
            ipv4="10.0.0.10",
            channel_id=1,
            username="admin",
            password="secret",
        )

    def _stable_now(self):
        return timezone.make_aware(
            datetime.combine(self.today, time(12, 0)),
            timezone.get_current_timezone(),
        )

    def _create_active_record(self):
        now = self._stable_now()
        self.slot.start_time = (
            timezone.localtime(now - timedelta(minutes=10)).time().replace(second=0, microsecond=0)
        )
        self.slot.during_time = timedelta(minutes=30)
        self.slot.save(update_fields=["start_time", "during_time", "updated_at"])
        assign_object_prisoners_from_placement(self.attendance_object, target_date=self.today)
        return AttendanceObjectRecord.objects.create(
            attendance_object=self.attendance_object,
            time_slot=self.slot,
            date=self.today,
            started_at=now - timedelta(minutes=10),
            finished_at=now + timedelta(minutes=20),
            status=AttendanceSessionStatus.ACTIVE,
            total_prisoners=1,
        )

    def _create_finished_record_for_date(self, target_date):
        assign_object_prisoners_from_placement(self.attendance_object, target_date=target_date)
        started_at = timezone.make_aware(
            datetime.combine(target_date, time(8, 0)),
            timezone.get_current_timezone(),
        )
        finished_at = started_at + timedelta(minutes=30)
        return AttendanceObjectRecord.objects.create(
            attendance_object=self.attendance_object,
            time_slot=self.slot,
            date=target_date,
            started_at=started_at,
            finished_at=finished_at,
            status=AttendanceSessionStatus.FINISHED,
            total_prisoners=1,
            missed_count=1,
        )

    def _build_payload(self, event_time, *, serial_no=1001):
        return {
            "dateTime": event_time.isoformat(),
            "eventType": "AccessControllerEvent",
            "eventState": "active",
            "ipAddress": self.device.ipv4,
            "channelID": self.device.channel_id,
            "AccessControllerEvent": {
                "majorEventType": 5,
                "subEventType": 76,
                "serialNo": serial_no,
                "verifyNo": 501,
                "employeeNoString": self.prisoner.face_employee_no,
                "name": self.prisoner.full_name,
                "currentVerifyMode": "faceOrFpOrCardOrPw",
                "statusValue": 0,
            },
        }

    def _create_guin_api_client(self):
        user = get_user_model().objects.create_user(
            phone="+998900000099",
            password="secret123",
            role=Role.GUIN,
            first_name="Guin",
            last_name="User",
            father_name="Testovich",
            full_name="Guin User Testovich",
            gender=Gender.MALE,
            division="Dashboard",
            position="Operator",
            title=EmployeTitle.LEYTINANT,
        )
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def _create_dashboard_history(self, total_records):
        for index in range(total_records):
            target_date = self.today - timedelta(days=index)
            self._create_finished_record_for_date(target_date)

    def test_generate_daily_attendance_occurrences_creates_object_record(self):
        created = generate_daily_attendance_occurrences(self.today)

        self.assertEqual(created, 1)
        record = AttendanceObjectRecord.objects.get(
            attendance_object=self.attendance_object,
            time_slot=self.slot,
            date=self.today,
        )
        self.assertEqual(record.time_slot.time_type, AttendanceTimeType.DAY)
        self.assertEqual(timezone.localtime(record.started_at).time(), time(8, 0))

    def test_process_faceid_event_marks_prisoner_present(self):
        object_record = self._create_active_record()
        assignment = AttendancePrisoner.objects.get(
            attendance_object=self.attendance_object,
            prisoner=self.prisoner,
            date=self.today,
        )

        process_faceid_event(self._build_payload(self._stable_now()))

        record = AttendanceRecord.objects.get(
            attendance_object_record=object_record,
            attendance_prisoner=assignment,
        )
        object_record.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(record.status, AttendanceRecordStatus.PRESENT)
        self.assertEqual(object_record.present_count, 1)
        self.assertEqual(assignment.status, AttendanceRecordStatus.PRESENT)

    def test_finished_session_without_event_becomes_missed(self):
        assign_object_prisoners_from_placement(self.attendance_object, target_date=self.today)
        object_record = AttendanceObjectRecord.objects.create(
            attendance_object=self.attendance_object,
            time_slot=self.slot,
            date=self.today,
            started_at=self._stable_now() - timedelta(hours=1),
            finished_at=self._stable_now() - timedelta(minutes=10),
            status=AttendanceSessionStatus.FINISHED,
            total_prisoners=1,
        )
        assignment = AttendancePrisoner.objects.get(
            attendance_object=self.attendance_object,
            prisoner=self.prisoner,
            date=self.today,
        )

        from apps.attendance.services import create_missed_records_for_finished_session

        create_missed_records_for_finished_session(object_record)

        record = AttendanceRecord.objects.get(
            attendance_object_record=object_record,
            attendance_prisoner=assignment,
        )
        object_record.refresh_from_db()
        self.assertEqual(record.status, AttendanceRecordStatus.MISSED)
        self.assertEqual(object_record.missed_count, 1)

    def test_close_finished_sessions_skips_already_finished_records(self):
        assign_object_prisoners_from_placement(self.attendance_object, target_date=self.today)
        object_record = AttendanceObjectRecord.objects.create(
            attendance_object=self.attendance_object,
            time_slot=self.slot,
            date=self.today,
            started_at=self._stable_now() - timedelta(hours=1),
            finished_at=self._stable_now() - timedelta(minutes=10),
            status=AttendanceSessionStatus.FINISHED,
            total_prisoners=1,
        )
        assignment = AttendancePrisoner.objects.get(
            attendance_object=self.attendance_object,
            prisoner=self.prisoner,
            date=self.today,
        )
        AttendanceRecord.objects.create(
            attendance_object_record=object_record,
            attendance_prisoner=assignment,
            prisoner=self.prisoner,
            timestamp=object_record.finished_at,
            status=AttendanceRecordStatus.MISSED,
        )

        updated = close_finished_sessions(now=self._stable_now())

        self.assertEqual(updated, 0)

    def test_object_level_dashboard_returns_active_and_finished(self):
        self._create_active_record()
        finished_slot = AttendenceTimeSlot.objects.create(
            time_type=AttendanceTimeType.NIGHT,
            start_time=timezone.localtime(self._stable_now() - timedelta(hours=2))
            .time()
            .replace(
                second=0,
                microsecond=0,
            ),
            during_time=timedelta(minutes=20),
        )
        AttendanceObjectTimeSlot.objects.create(
            attendance_object=self.attendance_object,
            time_slot=finished_slot,
        )
        AttendanceObjectRecord.objects.create(
            attendance_object=self.attendance_object,
            time_slot=finished_slot,
            date=self.today,
            started_at=self._stable_now() - timedelta(hours=2),
            finished_at=self._stable_now() - timedelta(hours=1),
            status=AttendanceSessionStatus.FINISHED,
            total_prisoners=1,
            missed_count=1,
        )
        user = SimpleNamespace(role="INSPEKTOR", object_id=self.place_object.id)

        data = get_object_level_dashboard(user, {}, now=self._stable_now())

        self.assertEqual(data["count"], 2)
        self.assertEqual(data["summary"]["active_sessions_count"], 1)
        self.assertEqual(data["summary"]["finished_sessions_count"], 1)
        self.assertEqual({item["status_label"] for item in data["items"]}, {"Faol", "Tugallangan"})
        self.assertEqual(data["items"][0]["display_status"], AttendanceSessionStatus.ACTIVE)
        self.assertEqual(data["items"][1]["display_status"], AttendanceSessionStatus.FINISHED)
        self.assertEqual(data["items"][0]["province_name"], self.province.name)

    def test_object_level_dashboard_emergency_check_in_response_and_filter(self):
        self._create_active_record()
        user = SimpleNamespace(role="INSPEKTOR", object_id=self.place_object.id)
        data = get_object_level_dashboard(user, {}, now=self._stable_now())
        self.assertIn("emergency_check", data["items"][0]["attendance_time"])
        self.assertFalse(data["items"][0]["attendance_time"]["emergency_check"])

        self.slot.emergency_check = True
        self.slot.save(update_fields=["emergency_check", "updated_at"])
        filtered = get_object_level_dashboard(
            user, {"emergency_check": "true"}, now=self._stable_now()
        )
        self.assertEqual(filtered["count"], 1)
        self.assertTrue(filtered["items"][0]["attendance_time"]["emergency_check"])

        none_match = get_object_level_dashboard(
            user, {"emergency_check": "false"}, now=self._stable_now()
        )
        self.assertEqual(none_match["count"], 0)

    def test_object_level_dashboard_requirement_check_in_response_and_filter(self):
        self._create_active_record()
        user = SimpleNamespace(role="INSPEKTOR", object_id=self.place_object.id)
        data = get_object_level_dashboard(user, {}, now=self._stable_now())
        self.assertIn("requirement_check", data["items"][0]["attendance_time"])
        self.assertFalse(data["items"][0]["attendance_time"]["requirement_check"])

        self.slot.requirement_check = True
        self.slot.save(update_fields=["requirement_check", "updated_at"])
        filtered = get_object_level_dashboard(
            user, {"requirement_check": "true"}, now=self._stable_now()
        )
        self.assertEqual(filtered["count"], 1)
        self.assertTrue(filtered["items"][0]["attendance_time"]["requirement_check"])

        none_match = get_object_level_dashboard(
            user, {"requirement_check": "false"}, now=self._stable_now()
        )
        self.assertEqual(none_match["count"], 0)

    def test_object_level_dashboard_returns_full_history_for_guin_and_kaloniya(self):
        self._create_active_record()
        yesterday = self.today - timedelta(days=1)
        self._create_finished_record_for_date(yesterday)

        inspector = SimpleNamespace(role="INSPEKTOR", object_id=self.place_object.id)
        guin = SimpleNamespace(role="GUIN")
        kaloniya_admin = SimpleNamespace(role="KALONIYA_ADMIN", colony_id=self.colony.id)

        inspector_data = get_object_level_dashboard(inspector, {}, now=self._stable_now())
        guin_data = get_object_level_dashboard(guin, {}, now=self._stable_now())
        kaloniya_data = get_object_level_dashboard(kaloniya_admin, {}, now=self._stable_now())
        filtered_guin_data = get_object_level_dashboard(
            guin, {"date": yesterday.isoformat()}, now=self._stable_now()
        )

        self.assertEqual(inspector_data["count"], 1)
        self.assertEqual(
            {item["date"] for item in inspector_data["items"]}, {self.today.isoformat()}
        )

        self.assertEqual(guin_data["count"], 2)
        self.assertEqual(
            {item["date"] for item in guin_data["items"]},
            {self.today.isoformat(), yesterday.isoformat()},
        )
        self.assertEqual(guin_data["items"][0]["date"], self.today.isoformat())
        self.assertEqual(guin_data["items"][1]["date"], yesterday.isoformat())

        self.assertEqual(kaloniya_data["count"], 2)
        self.assertEqual(
            {item["date"] for item in kaloniya_data["items"]},
            {self.today.isoformat(), yesterday.isoformat()},
        )
        self.assertEqual(kaloniya_data["items"][0]["date"], self.today.isoformat())
        self.assertEqual(kaloniya_data["items"][1]["date"], yesterday.isoformat())

        self.assertEqual(filtered_guin_data["count"], 1)
        self.assertEqual(filtered_guin_data["items"][0]["date"], yesterday.isoformat())

    def test_prisoner_level_dashboard_returns_scoped_data_for_allowed_roles(self):
        object_record = self._create_active_record()
        assignment = AttendancePrisoner.objects.get(
            attendance_object=self.attendance_object,
            prisoner=self.prisoner,
            date=self.today,
        )
        AttendanceRecord.objects.create(
            attendance_object_record=object_record,
            attendance_prisoner=assignment,
            prisoner=self.prisoner,
            timestamp=self._stable_now(),
            status=AttendanceRecordStatus.PRESENT,
        )

        inspector = SimpleNamespace(role="INSPEKTOR", object_id=self.place_object.id)
        mintaqa = SimpleNamespace(role="MINTAQA", region_id=self.region.id)
        manzil_koloniya = SimpleNamespace(
            role="MANZIL_KOLONIYA",
            colony_id=self.colony.id,
            object_id=self.place_object.id,
        )
        guin = SimpleNamespace(role="GUIN")
        params = {"date": self.today.isoformat()}

        inspector_data = get_prisoner_level_dashboard(inspector, params, now=self._stable_now())
        mintaqa_data = get_prisoner_level_dashboard(mintaqa, params, now=self._stable_now())
        manzil_koloniya_data = get_prisoner_level_dashboard(
            manzil_koloniya, params, now=self._stable_now()
        )
        guin_data = get_prisoner_level_dashboard(guin, params, now=self._stable_now())

        self.assertEqual(inspector_data["count"], 1)
        self.assertEqual(
            inspector_data["items"][0]["result_status"], AttendanceRecordStatus.PRESENT
        )
        self.assertEqual(inspector_data["items"][0]["province_name"], self.province.name)
        self.assertEqual(mintaqa_data["count"], 1)
        self.assertEqual(mintaqa_data["items"][0]["result_status"], AttendanceRecordStatus.PRESENT)
        self.assertEqual(manzil_koloniya_data["count"], 1)
        self.assertEqual(
            manzil_koloniya_data["items"][0]["result_status"],
            AttendanceRecordStatus.PRESENT,
        )
        self.assertEqual(guin_data["count"], 1)
        self.assertEqual(guin_data["items"][0]["result_status"], AttendanceRecordStatus.PRESENT)

    def test_prisoner_level_dashboard_returns_full_history_for_guin_and_kaloniya(self):
        today_record = self._create_active_record()
        today_assignment = AttendancePrisoner.objects.get(
            attendance_object=self.attendance_object,
            prisoner=self.prisoner,
            date=self.today,
        )
        AttendanceRecord.objects.create(
            attendance_object_record=today_record,
            attendance_prisoner=today_assignment,
            prisoner=self.prisoner,
            timestamp=self._stable_now(),
            status=AttendanceRecordStatus.PRESENT,
        )

        yesterday = self.today - timedelta(days=1)
        yesterday_record = self._create_finished_record_for_date(yesterday)
        yesterday_assignment = AttendancePrisoner.objects.get(
            attendance_object=self.attendance_object,
            prisoner=self.prisoner,
            date=yesterday,
        )
        AttendanceRecord.objects.create(
            attendance_object_record=yesterday_record,
            attendance_prisoner=yesterday_assignment,
            prisoner=self.prisoner,
            timestamp=yesterday_record.finished_at,
            status=AttendanceRecordStatus.MISSED,
        )

        inspector = SimpleNamespace(role="INSPEKTOR", object_id=self.place_object.id)
        guin = SimpleNamespace(role="GUIN")
        kaloniya_admin = SimpleNamespace(role="KALONIYA_ADMIN", colony_id=self.colony.id)

        inspector_data = get_prisoner_level_dashboard(inspector, {}, now=self._stable_now())
        guin_data = get_prisoner_level_dashboard(guin, {}, now=self._stable_now())
        kaloniya_data = get_prisoner_level_dashboard(kaloniya_admin, {}, now=self._stable_now())
        filtered_guin_data = get_prisoner_level_dashboard(
            guin, {"date": yesterday.isoformat()}, now=self._stable_now()
        )

        self.assertEqual(inspector_data["count"], 1)
        self.assertEqual(
            {item["date"] for item in inspector_data["items"]}, {self.today.isoformat()}
        )

        self.assertEqual(guin_data["count"], 2)
        self.assertEqual(
            {item["date"] for item in guin_data["items"]},
            {self.today.isoformat(), yesterday.isoformat()},
        )

        self.assertEqual(kaloniya_data["count"], 2)
        self.assertEqual(
            {item["date"] for item in kaloniya_data["items"]},
            {self.today.isoformat(), yesterday.isoformat()},
        )

        self.assertEqual(filtered_guin_data["count"], 1)
        self.assertEqual(filtered_guin_data["items"][0]["date"], yesterday.isoformat())

    def test_guin_object_level_dashboard_uses_limit_offset_pagination(self):
        client = self._create_guin_api_client()
        self._create_dashboard_history(total_records=25)

        first_page = client.get(reverse("attendance-guin-object-level"))
        second_page = client.get(
            reverse("attendance-guin-object-level"),
            data={"offset": 20},
        )

        self.assertEqual(first_page.status_code, 200)
        self.assertEqual(first_page.json()["count"], 25)
        self.assertEqual(first_page.json()["limit"], 20)
        self.assertEqual(first_page.json()["offset"], 0)
        self.assertEqual(len(first_page.json()["items"]), 20)
        self.assertIsNotNone(first_page.json()["next"])
        self.assertIsNone(first_page.json()["previous"])
        self.assertIn("summary", first_page.json())

        self.assertEqual(second_page.status_code, 200)
        self.assertEqual(second_page.json()["count"], 25)
        self.assertEqual(second_page.json()["offset"], 20)
        self.assertEqual(len(second_page.json()["items"]), 5)
        self.assertIsNone(second_page.json()["next"])
        self.assertIsNotNone(second_page.json()["previous"])

    def test_guin_prisoner_level_dashboard_uses_limit_offset_pagination(self):
        client = self._create_guin_api_client()
        self._create_dashboard_history(total_records=25)

        first_page = client.get(reverse("attendance-guin-prisoner-level"))
        second_page = client.get(
            reverse("attendance-guin-prisoner-level"),
            data={"offset": 20},
        )

        self.assertEqual(first_page.status_code, 200)
        self.assertEqual(first_page.json()["count"], 25)
        self.assertEqual(first_page.json()["limit"], 20)
        self.assertEqual(first_page.json()["offset"], 0)
        self.assertEqual(len(first_page.json()["items"]), 20)
        self.assertIsNotNone(first_page.json()["next"])
        self.assertIsNone(first_page.json()["previous"])

        self.assertEqual(second_page.status_code, 200)
        self.assertEqual(second_page.json()["count"], 25)
        self.assertEqual(second_page.json()["offset"], 20)
        self.assertEqual(len(second_page.json()["items"]), 5)
        self.assertIsNone(second_page.json()["next"])
        self.assertIsNotNone(second_page.json()["previous"])


class AttendanceAdminViewTests(TestCase):
    def setUp(self):
        self.region = Region.objects.create(name="Mintaqa 1", unique_id=1001)
        self.province = Province.objects.create(
            name="Tuman 1",
            region=self.region,
            unique_id=1002,
        )
        self.colony = Colony._default_manager.create(
            name="Koloniya 1",
            province=self.province,
            unique_id=1003,
        )
        self.object_type = ObjectType._default_manager.create(name="Turar joy")
        self.place_object = Object._default_manager.create(
            name="Obyekt 1",
            colony=self.colony,
            object_type=self.object_type,
            capacity=10,
            unique_id=1004,
        )
        self.admin_user = get_user_model().objects.create_superuser(
            phone="+998900000111",
            password="secret123",
            full_name="Admin User",
        )
        self.client.force_login(self.admin_user)

    def test_faceiddevice_admin_add_view_renders_plain_admin_form(self):
        response = self.client.get(reverse("admin:attendance_faceiddevice_add"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "data-chained-url")
        self.assertNotContains(response, "DOMContentLoaded")
