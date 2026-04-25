import json
from datetime import date, timedelta
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from apps.attendance.choices import AttendanceRecordStatus, AttendanceTimeType
from apps.attendance.models import (
    AttendanceObject,
    AttendancePrisoner,
    AttendanceRecord,
    AttendanceTime,
    AttendanceTimePrisoner,
)
from apps.base.choices import Gender
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.prisoners.models import Prisoner


class FakeCompareResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class AttendanceCameraCompareTests(TestCase):
    def _build_test_image(self, filename="face.jpg"):
        buffer = BytesIO()
        image = Image.new("RGB", (2, 2), color="white")
        image.save(buffer, format="JPEG")
        return SimpleUploadedFile(filename, buffer.getvalue(), content_type="image/jpeg")

    def test_compare_match_marks_missed_prisoner_present(self):
        with TemporaryDirectory() as temp_dir, override_settings(MEDIA_ROOT=temp_dir):
            region = Region.objects.create(name="Toshkent", unique_id=1)
            province = Province.objects.create(name="Yunusobod", region=region, unique_id=11)
            colony = Colony._default_manager.create(
                name="Koloniya-1",
                province=province,
                unique_id=111,
            )
            object_type = ObjectType._default_manager.create(name="Ish sexi")
            place_object = Object._default_manager.create(
                name="Sex-1",
                colony=colony,
                object_type=object_type,
                capacity=100,
                unique_id=1111,
            )
            attendance_object = AttendanceObject.objects.create(
                region=region,
                colony=colony,
                object=place_object,
            )
            prisoner = Prisoner.objects.create(
                first_name="Ali",
                last_name="Valiyev",
                father_name="Karimovich",
                full_name="Ali Valiyev Karimovich",
                gender=Gender.MALE,
                birth_date=date(1995, 1, 1),
                date_of_sentencing=date(2024, 1, 1),
                region=region,
                province=province,
                colony=colony,
                place_object=place_object,
                phone="+998900000001",
                face_employee_no="P-100",
                faceid_photo=self._build_test_image(),
            )
            assignment = AttendancePrisoner.objects.create(
                attendance_object=attendance_object,
                prisoner=prisoner,
            )
            now = timezone.now()
            attendance_time = AttendanceTime.objects.create(
                starts_at=now - timedelta(minutes=10),
                ends_at=now + timedelta(minutes=20),
                duration_minutes=30,
                time_type=AttendanceTimeType.DAY,
            )
            AttendanceTimePrisoner.objects.create(
                attendance_time=attendance_time,
                attendance_prisoner=assignment,
            )
            missed_record = AttendanceRecord.objects.create(
                attendance_time=attendance_time,
                attendance_object=attendance_object,
                attendance_prisoner=assignment,
                prisoner=prisoner,
                status=AttendanceRecordStatus.MISSED,
                recorded_at=now - timedelta(minutes=1),
                note="Kelmagan deb yopilgan.",
            )

            with patch(
                "apps.attendance_camera.services.requests.post",
                return_value=FakeCompareResponse({"user_id": str(prisoner.id), "matched": True}),
            ) as mocked_post:
                response = self.client.post(
                    "/uz/api/v1/attendance-camera/compare/",
                    data=json.dumps(
                        {
                            str(prisoner.id): [
                                "https://mobile/front1.jpg",
                                "https://mobile/front2.jpg",
                                "https://mobile/front3.jpg",
                            ]
                        }
                    ),
                    content_type="application/json",
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"user_id": str(prisoner.id), "matched": True})
            missed_record.refresh_from_db()
            self.assertEqual(missed_record.status, AttendanceRecordStatus.PRESENT)
            self.assertIn("Mobil kamera compare-faces", missed_record.note)
            compare_payload = mocked_post.call_args.kwargs["json"]
            self.assertEqual(compare_payload["user_id"], str(prisoner.id))
            self.assertEqual(compare_payload["front_image1"], "https://mobile/front1.jpg")
            self.assertTrue(compare_payload["back_image"].endswith(".jpg"))

    def test_compare_false_does_not_update_attendance(self):
        region = Region.objects.create(name="Toshkent", unique_id=1)
        province = Province.objects.create(name="Yunusobod", region=region, unique_id=11)
        colony = Colony._default_manager.create(
            name="Koloniya-1",
            province=province,
            unique_id=111,
        )
        object_type = ObjectType._default_manager.create(name="Ish sexi")
        place_object = Object._default_manager.create(
            name="Sex-1",
            colony=colony,
            object_type=object_type,
            capacity=100,
            unique_id=1111,
        )
        prisoner = Prisoner.objects.create(
            first_name="Ali",
            last_name="Valiyev",
            father_name="Karimovich",
            full_name="Ali Valiyev Karimovich",
            gender=Gender.MALE,
            birth_date=date(1995, 1, 1),
            date_of_sentencing=date(2024, 1, 1),
            region=region,
            province=province,
            colony=colony,
            place_object=place_object,
            phone="+998900000002",
            face_employee_no="P-101",
        )

        with patch(
            "apps.attendance_camera.services.requests.post",
            return_value=FakeCompareResponse({"user_id": str(prisoner.id), "matched": False}),
        ):
            response = self.client.post(
                "/uz/api/v1/attendance-camera/compare/",
                data=json.dumps({str(prisoner.id): ["https://mobile/front1.jpg"]}),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"user_id": str(prisoner.id), "matched": False})
        self.assertFalse(AttendanceRecord.objects.exists())

    def test_compare_marks_only_current_open_session_not_old_closed_one(self):
        with TemporaryDirectory() as temp_dir, override_settings(MEDIA_ROOT=temp_dir):
            region = Region.objects.create(name="Toshkent", unique_id=2)
            province = Province.objects.create(name="Chilonzor", region=region, unique_id=22)
            colony = Colony._default_manager.create(
                name="Koloniya-2",
                province=province,
                unique_id=222,
            )
            object_type = ObjectType._default_manager.create(name="Yashash joyi")
            place_object = Object._default_manager.create(
                name="Sex-2",
                colony=colony,
                object_type=object_type,
                capacity=120,
                unique_id=2222,
            )
            attendance_object = AttendanceObject.objects.create(
                region=region,
                colony=colony,
                object=place_object,
            )
            prisoner = Prisoner.objects.create(
                first_name="Hasan",
                last_name="Karimov",
                father_name="Aliyevich",
                full_name="Hasan Karimov Aliyevich",
                gender=Gender.MALE,
                birth_date=date(1996, 1, 1),
                date_of_sentencing=date(2024, 3, 1),
                region=region,
                province=province,
                colony=colony,
                place_object=place_object,
                phone="+998900000010",
                face_employee_no="P-202",
                faceid_photo=self._build_test_image("face2.jpg"),
            )
            assignment = AttendancePrisoner.objects.create(
                attendance_object=attendance_object,
                prisoner=prisoner,
            )
            closed_time = AttendanceTime.objects.create(
                starts_at=timezone.now() - timedelta(hours=2),
                ends_at=timezone.now() - timedelta(hours=1, minutes=30),
                duration_minutes=30,
                time_type=AttendanceTimeType.DAY,
            )
            current_time = AttendanceTime.objects.create(
                starts_at=timezone.now() - timedelta(minutes=10),
                ends_at=timezone.now() + timedelta(minutes=20),
                duration_minutes=30,
                time_type=AttendanceTimeType.DAY,
            )
            AttendanceTimePrisoner.objects.create(
                attendance_time=closed_time,
                attendance_prisoner=assignment,
            )
            AttendanceTimePrisoner.objects.create(
                attendance_time=current_time,
                attendance_prisoner=assignment,
            )
            old_record = AttendanceRecord.objects.create(
                attendance_time=closed_time,
                attendance_object=attendance_object,
                attendance_prisoner=assignment,
                prisoner=prisoner,
                status=AttendanceRecordStatus.MISSED,
                recorded_at=timezone.now() - timedelta(hours=1, minutes=30),
                note="Eski yopilgan session.",
            )

            with patch(
                "apps.attendance_camera.services.requests.post",
                return_value=FakeCompareResponse({"user_id": str(prisoner.id), "matched": True}),
            ):
                response = self.client.post(
                    "/uz/api/v1/attendance-camera/compare/",
                    data=json.dumps(
                        {
                            str(prisoner.id): [
                                "https://mobile/current1.jpg",
                                "https://mobile/current2.jpg",
                                "https://mobile/current3.jpg",
                            ]
                        }
                    ),
                    content_type="application/json",
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"user_id": str(prisoner.id), "matched": True})
            old_record.refresh_from_db()
            self.assertEqual(old_record.status, AttendanceRecordStatus.MISSED)
            current_record = AttendanceRecord.objects.get(
                attendance_time=current_time,
                prisoner=prisoner,
            )
            self.assertEqual(current_record.status, AttendanceRecordStatus.PRESENT)
