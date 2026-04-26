import json
from datetime import date, timedelta
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from apps.attendance.choices import (
    AttendanceRecordStatus,
    AttendanceSessionStatus,
    AttendanceTimeType,
)
from apps.attendance.models import (
    AttendanceObject,
    AttendanceObjectRecord,
    AttendanceObjectTimeSlot,
    AttendancePrisoner,
    AttendanceRecord,
    AttendenceTimeSlot,
)
from apps.attendance.services import assign_object_prisoners_from_placement
from apps.base.choices import Gender
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.prisoners.models import Prisoner


class AttendanceCameraCompareTests(TestCase):
    def _build_test_image(self, filename="face.jpg"):
        buffer = BytesIO()
        image = Image.new("RGB", (2, 2), color="white")
        image.save(buffer, format="JPEG")
        return SimpleUploadedFile(filename, buffer.getvalue(), content_type="image/jpeg")

    def _build_scope(self):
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
            name="Sex-1 yo'qlamasi",
        )
        return region, province, colony, place_object, attendance_object

    def _create_slot(self, attendance_object, *, start_time):
        slot = AttendenceTimeSlot.objects.create(
            time_type=AttendanceTimeType.DAY,
            start_time=start_time,
            during_time=timedelta(minutes=30),
        )
        AttendanceObjectTimeSlot.objects.create(attendance_object=attendance_object, time_slot=slot)
        return slot

    def test_compare_match_marks_missed_prisoner_present(self):
        with TemporaryDirectory() as temp_dir, override_settings(MEDIA_ROOT=temp_dir):
            region, province, colony, place_object, attendance_object = self._build_scope()
            now = timezone.now()
            slot = self._create_slot(
                attendance_object,
                start_time=timezone.localtime(now - timedelta(minutes=10))
                .time()
                .replace(
                    second=0,
                    microsecond=0,
                ),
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
            assign_object_prisoners_from_placement(attendance_object)
            assignment = AttendancePrisoner.objects.get(
                attendance_object=attendance_object,
                prisoner=prisoner,
                date=timezone.localdate(),
            )
            object_record = AttendanceObjectRecord.objects.create(
                attendance_object=attendance_object,
                time_slot=slot,
                date=timezone.localdate(),
                started_at=now - timedelta(minutes=10),
                finished_at=now + timedelta(minutes=20),
                status=AttendanceSessionStatus.ACTIVE,
                total_prisoners=1,
            )
            missed_record = AttendanceRecord.objects.create(
                attendance_object_record=object_record,
                attendance_prisoner=assignment,
                prisoner=prisoner,
                status=AttendanceRecordStatus.MISSED,
                timestamp=now - timedelta(minutes=1),
                note="Kelmagan deb yopilgan.",
            )

            with patch(
                "apps.attendance_camera.views.send_compare_request",
                return_value={"user_id": str(prisoner.id), "matched": True},
            ):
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
            missed_record.refresh_from_db()
            self.assertEqual(missed_record.status, AttendanceRecordStatus.PRESENT)
            self.assertIn("Mobil kamera compare-faces", missed_record.note)

    def test_compare_false_does_not_update_attendance(self):
        region, province, colony, place_object, _attendance_object = self._build_scope()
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
            "apps.attendance_camera.views.send_compare_request",
            return_value={"user_id": str(prisoner.id), "matched": False},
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
            region, province, colony, place_object, attendance_object = self._build_scope()
            now = timezone.now()
            old_slot = self._create_slot(
                attendance_object,
                start_time=timezone.localtime(now - timedelta(hours=2))
                .time()
                .replace(
                    second=0,
                    microsecond=0,
                ),
            )
            current_slot = self._create_slot(
                attendance_object,
                start_time=timezone.localtime(now - timedelta(minutes=10))
                .time()
                .replace(
                    second=0,
                    microsecond=0,
                ),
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
            assign_object_prisoners_from_placement(attendance_object)
            assignment = AttendancePrisoner.objects.get(
                attendance_object=attendance_object,
                prisoner=prisoner,
                date=timezone.localdate(),
            )
            old_record = AttendanceObjectRecord.objects.create(
                attendance_object=attendance_object,
                time_slot=old_slot,
                date=timezone.localdate(),
                started_at=now - timedelta(hours=2),
                finished_at=now - timedelta(hours=1, minutes=30),
                status=AttendanceSessionStatus.FINISHED,
                total_prisoners=1,
            )
            current_record = AttendanceObjectRecord.objects.create(
                attendance_object=attendance_object,
                time_slot=current_slot,
                date=timezone.localdate(),
                started_at=now - timedelta(minutes=10),
                finished_at=now + timedelta(minutes=20),
                status=AttendanceSessionStatus.ACTIVE,
                total_prisoners=1,
            )
            old_prisoner_record = AttendanceRecord.objects.create(
                attendance_object_record=old_record,
                attendance_prisoner=assignment,
                prisoner=prisoner,
                status=AttendanceRecordStatus.MISSED,
                timestamp=now - timedelta(hours=1, minutes=30),
                note="Eski yopilgan session.",
            )

            with patch(
                "apps.attendance_camera.views.send_compare_request",
                return_value={"user_id": str(prisoner.id), "matched": True},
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
            old_prisoner_record.refresh_from_db()
            self.assertEqual(old_prisoner_record.status, AttendanceRecordStatus.MISSED)
            self.assertTrue(
                AttendanceRecord.objects.filter(
                    attendance_object_record=current_record,
                    attendance_prisoner=assignment,
                    status=AttendanceRecordStatus.PRESENT,
                ).exists()
            )
