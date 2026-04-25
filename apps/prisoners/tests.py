"""Tests for the prisoners app."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from apps.attendance.models import AttendanceObject, AttendancePrisoner
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.prisoners.models import Prisoner, PrisonerStatus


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
