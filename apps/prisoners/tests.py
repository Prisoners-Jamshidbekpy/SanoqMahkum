"""Tests for the prisoners app."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APITestCase

from apps.attendance.models import AttendanceObject, AttendancePrisoner
from apps.base.choices import Gender
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.employes.choices import EmployeTitle, Role
from apps.employes.models import Employe
from apps.prisoners.api.v1.GUINDash.serializers import PrisonerListSerializer
from apps.prisoners.choices import Smena
from apps.prisoners.filters.prisoner_filters import PrisonerFilter
from apps.prisoners.models import (
    Disease,
    Prisoner,
    PrisonerDisease,
    PrisonerPropensity,
    PrisonerStatus,
    Propensity,
)


class FakeResponse:
    def __init__(self, text='{"statusCode":1}', status_code=200, ok=True):
        self.text = text
        self.status_code = status_code
        self.ok = ok

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.auth = None
        self.headers = {}
        self.request_calls = []
        self.post_calls = []

    def request(self, **kwargs):
        self.request_calls.append(kwargs)
        return FakeResponse()

    def post(self, url, files, timeout, verify):
        self.post_calls.append(
            {
                "url": url,
                "files": files,
                "timeout": timeout,
                "verify": verify,
            }
        )
        return FakeResponse()


class PrisonersImportCommandTests(TestCase):
    def _write_minimal_xlsx(self, path: Path, rows: list[list[object]]):
        shared_strings = []
        shared_string_rows = []
        for row in rows:
            normalized_row = []
            for value in row:
                if isinstance(value, str):
                    shared_strings.append(value)
                    normalized_row.append(("s", len(shared_strings) - 1))
                else:
                    normalized_row.append(("n", value))
            shared_string_rows.append(normalized_row)

        def shared_string_xml():
            items = "".join(
                f"<si><t>{self._xml_escape(value)}</t></si>" for value in shared_strings
            )
            return (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                f'count="{len(shared_strings)}" uniqueCount="{len(shared_strings)}">{items}</sst>'
            )

        sheet_rows = []
        for row_number, row in enumerate(shared_string_rows, start=1):
            cells = []
            for cell_type, cell_value in row:
                if cell_type == "s":
                    cells.append(f'<c t="s"><v>{cell_value}</v></c>')
                else:
                    cells.append(f"<c><v>{cell_value}</v></c>")
            sheet_rows.append(f'<row r="{row_number}">{"".join(cells)}</row>')

        sheet_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f"<sheetData>{''.join(sheet_rows)}</sheetData>"
            "</worksheet>"
        )
        workbook_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Prisoners" sheetId="1" r:id="rId1"/></sheets>'
            "</workbook>"
        )
        workbook_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/>'
            "</Relationships>"
        )

        with ZipFile(path, "w") as archive:
            archive.writestr("xl/workbook.xml", workbook_xml)
            archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
            archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)
            archive.writestr("xl/sharedStrings.xml", shared_string_xml())

    def _xml_escape(self, value: str) -> str:
        return (
            value.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    def test_prisoners_import_creates_prisoner_and_attendance_assignment(self):
        region = Region.objects.create(name="Mintaqa 1", unique_id=1)
        province = Province.objects.create(name="Toshkent viloyati", region=region, unique_id=11)
        colony = Colony._default_manager.create(name="48-son", province=province, unique_id=111)
        object_type = ObjectType._default_manager.create(name="Sex")
        status = PrisonerStatus.objects.create(name="Ishda")
        place_object = Object._default_manager.create(
            name="TAYHU",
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

        with TemporaryDirectory() as temp_dir:
            media_root = Path(temp_dir) / "media"
            media_root.mkdir()
            photo_dir = media_root / "prisoner"
            photo_dir.mkdir()

            buffer = BytesIO()
            image = Image.new("RGB", (2, 2), color="white")
            image.save(buffer, format="PNG")
            (photo_dir / "test.png").write_bytes(buffer.getvalue())

            xlsx_path = Path(temp_dir) / "import.xlsx"
            self._write_minimal_xlsx(
                xlsx_path,
                [
                    [
                        "tu",
                        "Ism",
                        "Otasining ismi",
                        "To'liq ism",
                        "Jins",
                        "Tug'ilgan sana",
                        "Jazo boshlanish sanasi",
                        "Rasm (fayl yo'li)",
                        "Viloyat",
                        "Tuman",
                        "Koloniya",
                        "Obyekt",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "last_name",
                        "first_name",
                        "father_name",
                        "full_name",
                        "gender",
                        "birth_date",
                        "date_of_sentencing",
                        "photo",
                        "region",
                        "province",
                        "colony",
                        "place_object",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "Karimov",
                        "Ali",
                        "Valiyevich",
                        "Karimov Ali Valiyevich",
                        "MALE",
                        "1995-01-02",
                        "2026-03-30",
                        "prisoner/test.png",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "101",
                    ],
                ],
            )

            with override_settings(MEDIA_ROOT=str(media_root)):
                call_command("prisoners_import", "--file", str(xlsx_path))

        prisoner = Prisoner.objects.get(full_name="Karimov Ali Valiyevich")
        self.assertEqual(prisoner.region, region)
        self.assertEqual(prisoner.province, province)
        self.assertEqual(prisoner.colony, colony)
        self.assertEqual(prisoner.place_object, place_object)
        self.assertEqual(prisoner.status, status)
        self.assertEqual(prisoner.face_employee_no, "101")
        self.assertTrue(prisoner.photo.name.endswith(".png"))
        self.assertTrue(prisoner.faceid_photo.name.endswith(".jpg"))
        self.assertTrue(
            AttendancePrisoner.objects.filter(
                attendance_object=attendance_object,
                prisoner=prisoner,
            ).exists()
        )

    def test_prisoners_import_accepts_excel_serial_dates(self):
        region = Region.objects.create(name="Mintaqa 1", unique_id=1)
        province = Province.objects.create(name="Toshkent viloyati", region=region, unique_id=11)
        colony = Colony._default_manager.create(name="48-son", province=province, unique_id=111)
        object_type = ObjectType._default_manager.create(name="Sex")
        status = PrisonerStatus.objects.create(name="Ishda")
        place_object = Object._default_manager.create(
            name="TAYHU",
            colony=colony,
            object_type=object_type,
            capacity=100,
            unique_id=1111,
        )

        with TemporaryDirectory() as temp_dir:
            media_root = Path(temp_dir) / "media"
            media_root.mkdir()

            xlsx_path = Path(temp_dir) / "import.xlsx"
            self._write_minimal_xlsx(
                xlsx_path,
                [
                    [
                        "tu",
                        "Ism",
                        "Otasining ismi",
                        "To'liq ism",
                        "Jins",
                        "Tug'ilgan sana",
                        "Jazo boshlanish sanasi",
                        "Rasm (fayl yo'li)",
                        "Viloyat",
                        "Tuman",
                        "Koloniya",
                        "Obyekt",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "last_name",
                        "first_name",
                        "father_name",
                        "full_name",
                        "gender",
                        "birth_date",
                        "date_of_sentencing",
                        "photo",
                        "region",
                        "province",
                        "colony",
                        "place_object",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "Karimov",
                        "Ali",
                        "Valiyevich",
                        "Karimov Ali Valiyevich",
                        "MALE",
                        35210,
                        46111,
                        "",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "202",
                    ],
                ],
            )

            with override_settings(MEDIA_ROOT=str(media_root)):
                call_command("prisoners_import", "--file", str(xlsx_path))

        prisoner = Prisoner.objects.get(full_name="Karimov Ali Valiyevich")
        self.assertEqual(prisoner.region, region)
        self.assertEqual(prisoner.province, province)
        self.assertEqual(prisoner.colony, colony)
        self.assertEqual(prisoner.place_object, place_object)
        self.assertEqual(prisoner.status, status)
        self.assertEqual(prisoner.face_employee_no, "202")
        self.assertEqual(str(prisoner.birth_date), "1996-05-25")
        self.assertEqual(str(prisoner.date_of_sentencing), "2026-03-30")

    def test_prisoners_faceid_import_sends_user_and_face_requests(self):
        fake_session = FakeSession()

        with TemporaryDirectory() as temp_dir:
            media_root = Path(temp_dir) / "media"
            media_root.mkdir()
            photo_dir = media_root / "prisoner"
            photo_dir.mkdir()

            buffer = BytesIO()
            image = Image.new("RGB", (2, 2), color="white")
            image.save(buffer, format="PNG")
            (photo_dir / "test.png").write_bytes(buffer.getvalue())

            xlsx_path = Path(temp_dir) / "faceid_import.xlsx"
            self._write_minimal_xlsx(
                xlsx_path,
                [
                    [
                        "Familiya",
                        "Ism",
                        "Otasining ismi",
                        "To'liq ism",
                        "Jins",
                        "Tug'ilgan sana",
                        "Jazo boshlanish sanasi",
                        "Rasm (fayl yo'li)",
                        "Viloyat",
                        "Tuman",
                        "Koloniya",
                        "Obyekt",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "last_name",
                        "first_name",
                        "father_name",
                        "full_name",
                        "gender",
                        "birth_date",
                        "date_of_sentencing",
                        "photo",
                        "region",
                        "province",
                        "colony",
                        "place_object",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "Karimov",
                        "Ali",
                        "Valiyevich",
                        "Karimov Ali Valiyevich",
                        "MALE",
                        "1995-01-02",
                        "2026-03-30",
                        "prisoner/test.png",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "501",
                    ],
                ],
            )

            with (
                override_settings(MEDIA_ROOT=str(media_root)),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.requests.Session",
                    return_value=fake_session,
                ),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.time.sleep",
                ) as sleep_mock,
            ):
                call_command(
                    "prisoners_faceid_import",
                    "--file",
                    str(xlsx_path),
                    "--host",
                    "192.168.88.234",
                    "--password",
                    "secret",
                    "--fdid",
                    "7",
                )

        self.assertEqual(len(fake_session.request_calls), 1)
        self.assertEqual(len(fake_session.post_calls), 1)

        user_call = fake_session.request_calls[0]
        self.assertEqual(user_call["method"], "POST")
        self.assertIn("/ISAPI/AccessControl/UserInfo/Record", user_call["url"])
        self.assertEqual(user_call["json"]["UserInfo"]["employeeNo"], "501")
        self.assertEqual(user_call["json"]["UserInfo"]["name"], "Karimov Ali Valiyevich")
        self.assertEqual(user_call["json"]["UserInfo"]["gender"], "male")

        face_call = fake_session.post_calls[0]
        self.assertIn("/ISAPI/Intelligent/FDLib/FaceDataRecord", face_call["url"])
        self.assertIn("FaceImage", face_call["files"])
        self.assertIn('"FDID": "7"', face_call["files"]["FaceDataRecord"][1])
        self.assertIn('"FPID": "501"', face_call["files"]["FaceDataRecord"][1])
        sleep_mock.assert_not_called()

    def test_prisoners_faceid_import_finds_images_next_to_excel(self):
        fake_session = FakeSession()

        with TemporaryDirectory() as temp_dir:
            media_root = Path(temp_dir) / "media"
            media_root.mkdir()
            excel_dir = Path(temp_dir) / "excel"
            excel_dir.mkdir()
            photo_dir = excel_dir / "prisoner"
            photo_dir.mkdir()

            buffer = BytesIO()
            image = Image.new("RGB", (2, 2), color="white")
            image.save(buffer, format="PNG")
            (photo_dir / "42.jpg").write_bytes(buffer.getvalue())

            xlsx_path = excel_dir / "faceid_import.xlsx"
            self._write_minimal_xlsx(
                xlsx_path,
                [
                    [
                        "Familiya",
                        "Ism",
                        "Otasining ismi",
                        "To'liq ism",
                        "Jins",
                        "Tug'ilgan sana",
                        "Jazo boshlanish sanasi",
                        "Rasm (fayl yo'li)",
                        "Viloyat",
                        "Tuman",
                        "Koloniya",
                        "Obyekt",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "last_name",
                        "first_name",
                        "father_name",
                        "full_name",
                        "gender",
                        "birth_date",
                        "date_of_sentencing",
                        "photo",
                        "region",
                        "province",
                        "colony",
                        "place_object",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "Karimov",
                        "Ali",
                        "Valiyevich",
                        "Karimov Ali Valiyevich",
                        "MALE",
                        "1995-01-02",
                        "2026-03-30",
                        "prisoner/42.jpg",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "777",
                    ],
                ],
            )

            with (
                override_settings(MEDIA_ROOT=str(media_root)),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.requests.Session",
                    return_value=fake_session,
                ),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.time.sleep",
                ) as sleep_mock,
            ):
                call_command(
                    "prisoners_faceid_import",
                    "--file",
                    str(xlsx_path),
                    "--host",
                    "192.168.88.234",
                    "--password",
                    "secret",
                )

        self.assertEqual(len(fake_session.post_calls), 1)
        sleep_mock.assert_not_called()

    def test_prisoners_faceid_import_waits_between_rows(self):
        fake_session = FakeSession()

        with TemporaryDirectory() as temp_dir:
            media_root = Path(temp_dir) / "media"
            media_root.mkdir()
            photo_dir = media_root / "prisoner"
            photo_dir.mkdir()

            buffer = BytesIO()
            image = Image.new("RGB", (2, 2), color="white")
            image.save(buffer, format="PNG")
            (photo_dir / "test1.png").write_bytes(buffer.getvalue())
            (photo_dir / "test2.png").write_bytes(buffer.getvalue())

            xlsx_path = Path(temp_dir) / "faceid_import.xlsx"
            self._write_minimal_xlsx(
                xlsx_path,
                [
                    [
                        "Familiya",
                        "Ism",
                        "Otasining ismi",
                        "To'liq ism",
                        "Jins",
                        "Tug'ilgan sana",
                        "Jazo boshlanish sanasi",
                        "Rasm (fayl yo'li)",
                        "Viloyat",
                        "Tuman",
                        "Koloniya",
                        "Obyekt",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "last_name",
                        "first_name",
                        "father_name",
                        "full_name",
                        "gender",
                        "birth_date",
                        "date_of_sentencing",
                        "photo",
                        "region",
                        "province",
                        "colony",
                        "place_object",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "Karimov",
                        "Ali",
                        "Valiyevich",
                        "Karimov Ali Valiyevich",
                        "MALE",
                        "1995-01-02",
                        "2026-03-30",
                        "prisoner/test1.png",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "501",
                    ],
                    [
                        "Hasanov",
                        "Vali",
                        "Aliyevich",
                        "Hasanov Vali Aliyevich",
                        "MALE",
                        "1995-01-02",
                        "2026-03-30",
                        "prisoner/test2.png",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "502",
                    ],
                ],
            )

            with (
                override_settings(MEDIA_ROOT=str(media_root)),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.requests.Session",
                    return_value=fake_session,
                ),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.time.sleep",
                ) as sleep_mock,
            ):
                call_command(
                    "prisoners_faceid_import",
                    "--file",
                    str(xlsx_path),
                    "--host",
                    "192.168.88.234",
                    "--password",
                    "secret",
                )

        sleep_mock.assert_called_once_with(1.0)

    def test_prisoners_faceid_import_filters_by_face_employee_no_range(self):
        fake_session = FakeSession()

        with TemporaryDirectory() as temp_dir:
            media_root = Path(temp_dir) / "media"
            media_root.mkdir()
            photo_dir = media_root / "prisoner"
            photo_dir.mkdir()

            buffer = BytesIO()
            image = Image.new("RGB", (2, 2), color="white")
            image.save(buffer, format="PNG")
            (photo_dir / "test1.png").write_bytes(buffer.getvalue())
            (photo_dir / "test2.png").write_bytes(buffer.getvalue())

            xlsx_path = Path(temp_dir) / "faceid_import.xlsx"
            self._write_minimal_xlsx(
                xlsx_path,
                [
                    [
                        "Familiya",
                        "Ism",
                        "Otasining ismi",
                        "To'liq ism",
                        "Jins",
                        "Tug'ilgan sana",
                        "Jazo boshlanish sanasi",
                        "Rasm (fayl yo'li)",
                        "Viloyat",
                        "Tuman",
                        "Koloniya",
                        "Obyekt",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "last_name",
                        "first_name",
                        "father_name",
                        "full_name",
                        "gender",
                        "birth_date",
                        "date_of_sentencing",
                        "photo",
                        "region",
                        "province",
                        "colony",
                        "place_object",
                        "status",
                        "face_employee_no ",
                    ],
                    [
                        "Karimov",
                        "Ali",
                        "Valiyevich",
                        "Karimov Ali Valiyevich",
                        "MALE",
                        "1995-01-02",
                        "2026-03-30",
                        "prisoner/test1.png",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "501",
                    ],
                    [
                        "Hasanov",
                        "Vali",
                        "Aliyevich",
                        "Hasanov Vali Aliyevich",
                        "MALE",
                        "1995-01-02",
                        "2026-03-30",
                        "prisoner/test2.png",
                        "Mintaqa 1",
                        "Toshkent viloyati",
                        "48-son",
                        "TAYHU",
                        "Ishda",
                        "502",
                    ],
                ],
            )

            with (
                override_settings(MEDIA_ROOT=str(media_root)),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.requests.Session",
                    return_value=fake_session,
                ),
                patch(
                    "apps.prisoners.management.commands.prisoners_faceid_import.time.sleep",
                ) as sleep_mock,
            ):
                call_command(
                    "prisoners_faceid_import",
                    "--file",
                    str(xlsx_path),
                    "--host",
                    "192.168.88.234",
                    "--password",
                    "secret",
                    "--face-employee-no-from",
                    "502",
                    "--face-employee-no-to",
                    "502",
                )

        self.assertEqual(len(fake_session.request_calls), 1)
        self.assertEqual(fake_session.request_calls[0]["json"]["UserInfo"]["employeeNo"], "502")
        self.assertEqual(len(fake_session.post_calls), 1)
        sleep_mock.assert_not_called()


class PrisonerAdminViewTests(TestCase):
    def setUp(self):
        self.region = Region.objects.create(name="Mintaqa test", unique_id=9001)
        self.province = Province.objects.create(
            name="Tuman test",
            region=self.region,
            unique_id=9002,
        )
        self.colony = Colony._default_manager.create(
            name="Koloniya test",
            province=self.province,
            unique_id=9003,
        )
        self.object_type = ObjectType._default_manager.create(name="Obyekt turi test")
        self.place_object = Object._default_manager.create(
            name="Obyekt test",
            colony=self.colony,
            object_type=self.object_type,
            capacity=20,
            unique_id=9004,
        )
        self.status = PrisonerStatus.objects.create(name="Jarayonda")
        self.prisoner = Prisoner.objects.create(
            first_name="Ali",
            last_name="Karimov",
            father_name="Valiyevich",
            full_name="Ali Karimov Valiyevich",
            gender="male",
            birth_date="1995-01-01",
            date_of_sentencing="2024-01-01",
            region=self.region,
            province=self.province,
            colony=self.colony,
            place_object=self.place_object,
            status=self.status,
            phone="+998900001234",
        )
        self.admin_user = get_user_model().objects.create_superuser(
            phone="+998900001235",
            password="secret123",
            full_name="Admin User",
        )
        self.client.force_login(self.admin_user)

    def test_prisoner_admin_change_view_renders_plain_admin_form(self):
        response = self.client.get(
            reverse("admin:prisoners_prisoner_change", args=[self.prisoner.pk]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "smart_selects")
        self.assertNotContains(response, "data-chained-url")
        self.assertNotContains(response, "DOMContentLoaded")


class PrisonerSmenaSerializerAndFilterTests(TestCase):
    def setUp(self):
        self.region = Region.objects.create(name="Mintaqa smena", unique_id=9101)
        self.province = Province.objects.create(
            name="Tuman smena",
            region=self.region,
            unique_id=9102,
        )
        self.colony = Colony._default_manager.create(
            name="Koloniya smena",
            province=self.province,
            unique_id=9103,
        )
        self.object_type = ObjectType._default_manager.create(name="Obyekt turi smena")
        self.place_object = Object._default_manager.create(
            name="Obyekt smena",
            colony=self.colony,
            object_type=self.object_type,
            capacity=30,
            unique_id=9104,
        )
        self.status = PrisonerStatus.objects.create(name="Smenadagi")
        self.first_prisoner = Prisoner.objects.create(
            first_name="Ali",
            last_name="Smena",
            father_name="Birinchi",
            full_name="Ali Smena Birinchi",
            gender="male",
            birth_date="1995-01-01",
            date_of_sentencing="2024-01-01",
            region=self.region,
            province=self.province,
            colony=self.colony,
            place_object=self.place_object,
            status=self.status,
            phone="+998900009101",
            smena=Smena.FIRST,
        )
        self.second_prisoner = Prisoner.objects.create(
            first_name="Vali",
            last_name="Smena",
            father_name="Ikkinchi",
            full_name="Vali Smena Ikkinchi",
            gender="male",
            birth_date="1996-01-01",
            date_of_sentencing="2024-01-02",
            region=self.region,
            province=self.province,
            colony=self.colony,
            place_object=self.place_object,
            status=self.status,
            phone="+998900009102",
            smena=Smena.SECOND,
        )

    def test_prisoner_list_serializer_includes_smena_fields(self):
        data = PrisonerListSerializer(self.first_prisoner).data

        self.assertEqual(data["smena"], Smena.FIRST)
        self.assertEqual(data["smena_label"], self.first_prisoner.get_smena_display())

    def test_prisoner_filter_filters_by_smena(self):
        prisoner_filter = PrisonerFilter(
            data={"smena": Smena.SECOND},
            queryset=Prisoner.objects.all(),
        )

        self.assertEqual(list(prisoner_filter.qs), [self.second_prisoner])

    def test_prisoner_list_serializer_includes_propensities(self):
        prop = Propensity.objects.create(
            name="Aggressive",
            degree="High",
            description="Test",
        )
        PrisonerPropensity.objects.create(prisoner=self.first_prisoner, propensity=prop)
        data = PrisonerListSerializer(self.first_prisoner).data

        self.assertEqual(len(data["propensities"]), 1)
        self.assertEqual(data["propensities"][0]["id"], prop.id)
        self.assertEqual(data["propensities"][0]["name"], "Aggressive")
        self.assertEqual(data["propensities"][0]["degree"], "High")

    def test_prisoner_filter_filters_by_propensity_id(self):
        prop = Propensity.objects.create(name="P1", degree="A")
        PrisonerPropensity.objects.create(prisoner=self.first_prisoner, propensity=prop)

        prisoner_filter = PrisonerFilter(
            data={"propensity": str(prop.id)},
            queryset=Prisoner.objects.all(),
        )
        self.assertEqual(list(prisoner_filter.qs), [self.first_prisoner])

    def test_prisoner_filter_filters_by_has_propensity(self):
        prop = Propensity.objects.create(name="P2", degree="B")
        PrisonerPropensity.objects.create(prisoner=self.first_prisoner, propensity=prop)

        with_propensity_filter = PrisonerFilter(
            data={"has_propensity": "true"},
            queryset=Prisoner.objects.all(),
        )
        without_propensity_filter = PrisonerFilter(
            data={"has_propensity": "false"},
            queryset=Prisoner.objects.all(),
        )

        self.assertEqual(list(with_propensity_filter.qs), [self.first_prisoner])
        self.assertEqual(list(without_propensity_filter.qs), [self.second_prisoner])

    def test_prisoner_filter_filters_by_disease_id(self):
        disease = Disease.objects.create(name="Astma")
        PrisonerDisease.objects.create(prisoner=self.first_prisoner, disease=disease)

        prisoner_filter = PrisonerFilter(
            data={"disease": str(disease.id)},
            queryset=Prisoner.objects.all(),
        )

        self.assertEqual(list(prisoner_filter.qs), [self.first_prisoner])

    def test_prisoner_filter_filters_by_disease_name(self):
        disease = Disease.objects.create(name="Gipertoniya")
        PrisonerDisease.objects.create(prisoner=self.first_prisoner, disease=disease)

        prisoner_filter = PrisonerFilter(
            data={"disease": "Gipert"},
            queryset=Prisoner.objects.all(),
        )

        self.assertEqual(list(prisoner_filter.qs), [self.first_prisoner])

    def test_prisoner_filter_filters_by_has_disease(self):
        disease = Disease.objects.create(name="Bronxit")
        PrisonerDisease.objects.create(prisoner=self.first_prisoner, disease=disease)

        with_disease_filter = PrisonerFilter(
            data={"has_disease": "true"},
            queryset=Prisoner.objects.all(),
        )
        without_disease_filter = PrisonerFilter(
            data={"has_disease": "false"},
            queryset=Prisoner.objects.all(),
        )

        self.assertEqual(list(with_disease_filter.qs), [self.first_prisoner])
        self.assertEqual(list(without_disease_filter.qs), [self.second_prisoner])


class PrisonerExcelExportTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.region_one = Region.objects.create(name="Toshkent mintaqa", unique_id=9201)
        self.region_two = Region.objects.create(name="Samarqand mintaqa", unique_id=9202)

        self.province_one = Province.objects.create(
            name="Toshkent viloyati",
            region=self.region_one,
            unique_id=9211,
        )
        self.province_two = Province.objects.create(
            name="Samarqand viloyati",
            region=self.region_two,
            unique_id=9212,
        )

        self.colony_one = Colony._default_manager.create(
            name="48-son",
            province=self.province_one,
            unique_id=9221,
        )
        self.colony_two = Colony._default_manager.create(
            name="49-son",
            province=self.province_two,
            unique_id=9222,
        )

        self.object_type = ObjectType._default_manager.create(name="Sex")
        self.object_one = Object._default_manager.create(
            name="TAYHU",
            colony=self.colony_one,
            object_type=self.object_type,
            capacity=50,
            unique_id=9231,
        )
        self.object_two = Object._default_manager.create(
            name="INTER GROUP",
            colony=self.colony_one,
            object_type=self.object_type,
            capacity=50,
            unique_id=9232,
        )
        self.object_three = Object._default_manager.create(
            name="SAM TEXTILE",
            colony=self.colony_two,
            object_type=self.object_type,
            capacity=50,
            unique_id=9233,
        )

        self.status = PrisonerStatus.objects.create(name="Ishda")

        self.object_prisoner = self._create_prisoner(
            full_name="Ali Karimov",
            phone="+998900009201",
            place_object=self.object_one,
        )
        self.colony_prisoner = self._create_prisoner(
            full_name="Vali Xasanov",
            phone="+998900009202",
            place_object=self.object_two,
        )
        self.foreign_prisoner = self._create_prisoner(
            full_name="Sardor Eshonov",
            phone="+998900009203",
            place_object=self.object_three,
        )

        self.superadmin_user = self._create_user(
            phone="+998900009211",
            role=Role.SUPERADMIN,
        )
        self.guin_user = self._create_user(
            phone="+998900009212",
            role=Role.GUIN,
        )
        self.mintaqa_user = self._create_user(
            phone="+998900009213",
            role=Role.MINTAQA,
            region=self.region_one,
            province=self.province_one,
        )
        self.mintaqa_admin_user = self._create_user(
            phone="+998900009214",
            role=Role.MINTAQA_ADMIN,
            region=self.region_one,
            province=self.province_one,
        )
        self.kaloniya_admin_user = self._create_user(
            phone="+998900009215",
            role=Role.KALONIYA_ADMIN,
            region=self.region_one,
            province=self.province_one,
            colony=self.colony_one,
        )
        self.kaloniya_user = self._create_user(
            phone="+998900009216",
            role=Role.MANZIL_KOLONIYA,
            region=self.region_one,
            province=self.province_one,
            colony=self.colony_one,
            place_object=self.object_one,
        )

    def _create_prisoner(self, *, full_name: str, phone: str, place_object: Object) -> Prisoner:
        first_name, last_name = full_name.split()
        return Prisoner.objects.create(
            first_name=first_name,
            last_name=last_name,
            father_name="Testovich",
            full_name=full_name,
            gender=Gender.MALE,
            birth_date="1995-01-01",
            date_of_sentencing="2026-03-30",
            phone=phone,
            region=place_object.colony.province.region,
            province=place_object.colony.province,
            colony=place_object.colony,
            place_object=place_object,
            status=self.status,
        )

    def _create_user(
        self,
        *,
        phone: str,
        role: str,
        region: Region | None = None,
        province: Province | None = None,
        colony: Colony | None = None,
        place_object: Object | None = None,
    ) -> Employe:
        return Employe.objects.create_user(
            phone=phone,
            password="secret123",
            first_name=role.lower(),
            last_name="user",
            father_name="test",
            full_name=f"{role} user",
            gender=Gender.MALE,
            role=role,
            division="Nazorat",
            position="Operator",
            title=EmployeTitle.SERJANT,
            region=region,
            province=province,
            colony=colony,
            object=place_object,
            is_staff=role == Role.SUPERADMIN,
            is_superuser=role == Role.SUPERADMIN,
        )

    def _read_sheet_xml(self, response) -> str:
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertTrue(response["Content-Disposition"].endswith('.xlsx"'))
        with ZipFile(BytesIO(response.content)) as archive:
            return archive.read("xl/worksheets/sheet1.xml").decode("utf-8")

    def test_excel_export_respects_role_scopes(self):
        scenarios = [
            {
                "label": "superadmin",
                "user": self.superadmin_user,
                "url": reverse("guin-prisoner-list"),
                "params": {"export": "xlsx", "limit": 1},
                "visible": {
                    self.object_prisoner.full_name,
                    self.colony_prisoner.full_name,
                    self.foreign_prisoner.full_name,
                },
                "hidden": set(),
            },
            {
                "label": "guin",
                "user": self.guin_user,
                "url": reverse("guin-prisoner-list-scoped"),
                "params": {"export": "xlsx"},
                "visible": {
                    self.object_prisoner.full_name,
                    self.colony_prisoner.full_name,
                    self.foreign_prisoner.full_name,
                },
                "hidden": set(),
            },
            {
                "label": "mintaqa",
                "user": self.mintaqa_user,
                "url": reverse("mintaqa-prisoner-list"),
                "params": {"export": "xlsx"},
                "visible": {
                    self.object_prisoner.full_name,
                    self.colony_prisoner.full_name,
                },
                "hidden": {self.foreign_prisoner.full_name},
            },
            {
                "label": "mintaqa_admin",
                "user": self.mintaqa_admin_user,
                "url": reverse("mintaqa-prisoner-list"),
                "params": {"export": "xlsx"},
                "visible": {
                    self.object_prisoner.full_name,
                    self.colony_prisoner.full_name,
                },
                "hidden": {self.foreign_prisoner.full_name},
            },
            {
                "label": "kaloniya_admin",
                "user": self.kaloniya_admin_user,
                "url": reverse("manzil-koloniya-prisoner-list"),
                "params": {"export": "xlsx"},
                "visible": {
                    self.object_prisoner.full_name,
                    self.colony_prisoner.full_name,
                },
                "hidden": {self.foreign_prisoner.full_name},
            },
            {
                "label": "kaloniya",
                "user": self.kaloniya_user,
                "url": reverse("manzil-koloniya-prisoner-list"),
                "params": {"export": "xlsx"},
                "visible": {self.object_prisoner.full_name},
                "hidden": {
                    self.colony_prisoner.full_name,
                    self.foreign_prisoner.full_name,
                },
            },
        ]

        for scenario in scenarios:
            with self.subTest(role=scenario["label"]):
                self.client.force_authenticate(scenario["user"])
                response = self.client.get(scenario["url"], scenario["params"])

                self.assertEqual(response.status_code, 200)
                sheet_xml = self._read_sheet_xml(response)
                self.assertIn("Mahkumlar ro'yxati", sheet_xml)
                self.assertIn("Tug'ilgan sana", sheet_xml)
                self.assertIn("Pasport seriyasi", sheet_xml)

                for prisoner_name in scenario["visible"]:
                    self.assertIn(prisoner_name, sheet_xml)
                for prisoner_name in scenario["hidden"]:
                    self.assertNotIn(prisoner_name, sheet_xml)

    def test_json_list_still_returns_paginated_response_without_export(self):
        self.client.force_authenticate(self.guin_user)

        response = self.client.get(
            reverse("guin-prisoner-list"),
            {"limit": 1, "offset": 0},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.data["count"], 3)
        self.assertEqual(len(response.data["results"]), 1)
