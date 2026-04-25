from datetime import date, datetime, time, timedelta

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.attendance.choices import AttendanceTimeType, FaceIDEventStatus
from apps.attendance.models import (
    AttendanceDailySlot,
    AttendanceObject,
    AttendancePrisoner,
    AttendanceRecord,
    AttendanceTime,
    AttendanceTimeObject,
    AttendanceTimePrisoner,
    FaceIDDevice,
)
from apps.attendance.services import (
    assign_object_prisoners_from_placement,
    extract_event_fields,
    generate_daily_attendance_occurrences,
    is_successful_face_event,
    process_faceid_event,
    should_enqueue_payload,
)
from apps.base.choices import Gender
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.prisoners.models import Prisoner


class FaceIDEventServiceTests(SimpleTestCase):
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

    def test_non_face_event_is_rejected(self):
        payload = {
            "dateTime": "2026-04-23T20:00:00+05:00",
            "eventType": "AccessControllerEvent",
            "eventState": "active",
            "AccessControllerEvent": {
                "majorEventType": 5,
                "subEventType": 12,
                "currentVerifyMode": "cardOnly",
                "statusValue": 0,
            },
        }

        accepted, reason = is_successful_face_event(payload)

        self.assertFalse(accepted)
        self.assertIn("Face", reason)


class DailyAttendanceSlotTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.target_date = self.today + timedelta(days=1)
        self.region = Region.objects.create(name="Toshkent", unique_id=1)
        self.province = Province.objects.create(
            name="Yunusobod",
            region=self.region,
            unique_id=11,
        )
        self.colony = Colony._default_manager.create(
            name="Koloniya-1",
            province=self.province,
            unique_id=111,
        )
        self.object_type = ObjectType._default_manager.create(name="Ish sexi")
        self.object = Object._default_manager.create(
            name="Sex-1",
            colony=self.colony,
            object_type=self.object_type,
            capacity=100,
            unique_id=1111,
        )
        self.attendance_object = AttendanceObject.objects.create(
            region=self.region,
            colony=self.colony,
            object=self.object,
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
            place_object=self.object,
            phone="+998900000001",
            face_employee_no="P-100",
        )
        self.assignment = AttendancePrisoner.objects.create(
            attendance_object=self.attendance_object,
            prisoner=self.prisoner,
        )
        self.slot = AttendanceDailySlot.objects.create(
            attendance_object=self.attendance_object,
            start_time=time(2, 0),
        )
        self.device = FaceIDDevice.objects.create(
            region=self.region,
            colony=self.colony,
            object=self.object,
            ipv4="10.0.0.10",
            channel_id=1,
            username="admin",
            password="secret",
        )

    def build_payload(self, event_time, *, serial_no):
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

    def test_generate_daily_occurrence_creates_links(self):
        created = generate_daily_attendance_occurrences(self.target_date)

        self.assertEqual(created, 1)

        occurrence = AttendanceTime.objects.get(slot=self.slot, occurrence_date=self.target_date)
        self.assertEqual(occurrence.duration_minutes, 30)
        self.assertEqual(occurrence.time_type, AttendanceTimeType.NIGHT)
        self.assertEqual(timezone.localtime(occurrence.starts_at).time(), time(2, 0))
        self.assertTrue(
            AttendanceTimeObject.objects.filter(
                attendance_time=occurrence,
                attendance_object=self.attendance_object,
            ).exists()
        )
        self.assertTrue(
            AttendanceTimePrisoner.objects.filter(
                attendance_time=occurrence,
                attendance_prisoner=self.assignment,
            ).exists()
        )

        created_again = generate_daily_attendance_occurrences(self.target_date)
        self.assertEqual(created_again, 0)
        self.assertEqual(AttendanceTime.objects.filter(slot=self.slot).count(), 1)

    def test_assignment_faceid_identifier_defaults_from_prisoner_employee_no(self):
        self.assertEqual(self.assignment.faceid_identifier, self.prisoner.face_employee_no)

    def test_new_assignment_is_linked_to_today_occurrence_immediately(self):
        second_prisoner = Prisoner.objects.create(
            first_name="Hasan",
            last_name="Karimov",
            father_name="Aliyevich",
            full_name="Hasan Karimov Aliyevich",
            gender=Gender.MALE,
            birth_date=date(1994, 1, 1),
            date_of_sentencing=date(2024, 2, 1),
            region=self.region,
            province=self.province,
            colony=self.colony,
            place_object=self.object,
            phone="+998900000002",
            face_employee_no="P-200",
        )

        with self.captureOnCommitCallbacks(execute=True):
            second_assignment = AttendancePrisoner.objects.create(
                attendance_object=self.attendance_object,
                prisoner=second_prisoner,
            )

        today_occurrence = AttendanceTime.objects.get(
            slot=self.slot,
            occurrence_date=self.today,
        )
        self.assertTrue(
            AttendanceTimePrisoner.objects.filter(
                attendance_time=today_occurrence,
                attendance_prisoner=second_assignment,
            ).exists()
        )
        self.assertEqual(second_assignment.faceid_identifier, second_prisoner.face_employee_no)

    def test_assign_object_prisoners_from_placement_adds_all_object_prisoners(self):
        generate_daily_attendance_occurrences(self.today)

        second_prisoner = Prisoner.objects.create(
            first_name="Sardor",
            last_name="Karimov",
            father_name="Aliyevich",
            full_name="Sardor Karimov Aliyevich",
            gender=Gender.MALE,
            birth_date=date(1993, 1, 1),
            date_of_sentencing=date(2024, 2, 1),
            region=self.region,
            province=self.province,
            colony=self.colony,
            place_object=self.object,
            phone="+998900000003",
            face_employee_no="P-300",
        )

        added_count = assign_object_prisoners_from_placement(self.attendance_object)

        self.assertEqual(added_count, 1)
        second_assignment = AttendancePrisoner.objects.get(
            attendance_object=self.attendance_object,
            prisoner=second_prisoner,
        )
        today_occurrence = AttendanceTime.objects.get(slot=self.slot, occurrence_date=self.today)
        self.assertTrue(
            AttendanceTimePrisoner.objects.filter(
                attendance_time=today_occurrence,
                attendance_prisoner=second_assignment,
            ).exists()
        )
        self.assertEqual(second_assignment.faceid_identifier, second_prisoner.face_employee_no)

    def test_process_faceid_event_uses_generated_occurrence(self):
        event_time = timezone.make_aware(datetime.combine(self.target_date, time(2, 10)))

        event = process_faceid_event(self.build_payload(event_time, serial_no=1001))

        occurrence = AttendanceTime.objects.get(slot=self.slot, occurrence_date=self.target_date)
        record = AttendanceRecord.objects.get(attendance_time=occurrence, prisoner=self.prisoner)

        self.assertEqual(event.attendance_time, occurrence)
        self.assertEqual(event.processing_status, FaceIDEventStatus.ACCEPTED)
        self.assertEqual(record.event, event)
        self.assertEqual(record.device, self.device)

    def test_process_faceid_event_outside_30_min_window_is_ignored(self):
        event_time = timezone.make_aware(datetime.combine(self.target_date, time(2, 31)))

        event = process_faceid_event(self.build_payload(event_time, serial_no=1002))

        self.assertEqual(event.processing_status, FaceIDEventStatus.IGNORED)
        self.assertEqual(
            event.processing_note,
            "Event faol attendance oynasiga tushmadi.",
        )
        self.assertFalse(AttendanceRecord.objects.exists())

    def test_no_access_event_with_employee_no_is_still_accepted(self):
        event_time = timezone.make_aware(datetime.combine(self.target_date, time(2, 10)))
        payload = self.build_payload(event_time, serial_no=1003)
        payload["AccessControllerEvent"]["subEventType"] = 12
        payload["AccessControllerEvent"]["currentVerifyMode"] = "cardOnly"
        payload["AccessControllerEvent"]["statusValue"] = 1

        should_enqueue, reason, extracted = should_enqueue_payload(payload)
        event = process_faceid_event(payload)

        occurrence = AttendanceTime.objects.get(slot=self.slot, occurrence_date=self.target_date)
        record = AttendanceRecord.objects.get(attendance_time=occurrence, prisoner=self.prisoner)

        self.assertTrue(should_enqueue)
        self.assertEqual(reason, "")
        self.assertEqual(extracted.employee_no, self.prisoner.face_employee_no)
        self.assertEqual(event.processing_status, FaceIDEventStatus.ACCEPTED)
        self.assertTrue(event.is_successful)
        self.assertEqual(record.event, event)

    def test_authenticated_via_face_event_with_employee_no_is_accepted(self):
        event_time = timezone.make_aware(datetime.combine(self.target_date, time(2, 11)))
        payload = self.build_payload(event_time, serial_no=1004)
        payload["AccessControllerEvent"]["subEventType"] = 1
        payload["AccessControllerEvent"]["currentVerifyMode"] = "Authenticated via Face."
        payload["AccessControllerEvent"]["statusValue"] = 1

        should_enqueue, reason, extracted = should_enqueue_payload(payload)
        event = process_faceid_event(payload)

        occurrence = AttendanceTime.objects.get(slot=self.slot, occurrence_date=self.target_date)
        record = AttendanceRecord.objects.get(attendance_time=occurrence, prisoner=self.prisoner)

        self.assertTrue(should_enqueue)
        self.assertEqual(reason, "")
        self.assertEqual(extracted.employee_no, self.prisoner.face_employee_no)
        self.assertEqual(event.processing_status, FaceIDEventStatus.ACCEPTED)
        self.assertTrue(event.is_successful)
        self.assertEqual(record.event, event)

    def test_faceid_identifier_matches_prisoner_face_employee_no_for_event_lookup(self):
        event_time = timezone.make_aware(datetime.combine(self.target_date, time(2, 12)))
        payload = self.build_payload(event_time, serial_no=1005)
        payload["AccessControllerEvent"]["employeeNoString"] = self.assignment.faceid_identifier

        should_enqueue, reason, extracted = should_enqueue_payload(payload)
        event = process_faceid_event(payload)

        occurrence = AttendanceTime.objects.get(slot=self.slot, occurrence_date=self.target_date)
        record = AttendanceRecord.objects.get(attendance_time=occurrence, prisoner=self.prisoner)

        self.assertTrue(should_enqueue)
        self.assertEqual(reason, "")
        self.assertEqual(extracted.employee_no, self.prisoner.face_employee_no)
        self.assertEqual(event.attendance_prisoner, self.assignment)
        self.assertEqual(event.processing_status, FaceIDEventStatus.ACCEPTED)
        self.assertEqual(record.event, event)

    def test_prisoner_employee_no_update_syncs_assignment_identifier(self):
        self.prisoner.face_employee_no = "P-101"
        with self.captureOnCommitCallbacks(execute=True):
            self.prisoner.save(update_fields=["face_employee_no", "updated_at"])

        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.faceid_identifier, "P-101")

    def test_attendance_time_str_uses_local_timezone_display(self):
        occurrence = AttendanceTime.objects.create(
            slot=self.slot,
            occurrence_date=self.target_date,
            starts_at=timezone.make_aware(datetime.combine(self.target_date, time(7, 0))),
            duration_minutes=30,
            time_type=AttendanceTimeType.DAY,
        )

        display = str(occurrence)

        self.assertIn(self.target_date.isoformat(), display)
        self.assertIn("07:00:00", display)
        self.assertNotIn("+00:00", display)
