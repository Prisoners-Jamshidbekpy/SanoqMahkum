from __future__ import annotations

import json
import mimetypes
import os
import time
from pathlib import Path
from typing import ClassVar
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from requests.auth import HTTPDigestAuth

USER_INFO_ENDPOINT = "/ISAPI/AccessControl/UserInfo/Record?format=json"
FACE_DATA_ENDPOINT = "/ISAPI/Intelligent/FDLib/FaceDataRecord?format=json"
ACCESS_PERMISSION_ENDPOINTS = (
    "/ISAPI/AccessControl/UserRightPlan/Record?format=json",
    "/ISAPI/AccessControl/RightPlan/Template?format=json",
)


def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def build_base_url(host: str, use_https: bool) -> str:
    scheme = "https" if use_https else "http"
    return f"{scheme}://{host.strip().rstrip('/')}"


class Command(BaseCommand):
    help = (
        "Send prisoners from XLSX to Hikvision FaceID terminal using the same logic "
        "as tests/HicvisionFaceID/faceidaddInfo.py."
    )

    DEFAULT_FILE: ClassVar = Path("apps/prisoners/management/prisoners_import_TAYHU.xlsx")
    EXCEL_NS: ClassVar = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    COMMON_EXTENSIONS: ClassVar = (".jpg", ".jpeg", ".png", ".webp")

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default=str(self.DEFAULT_FILE),
            help=(
                "XLSX file path. Defaults to apps/prisoners/management/prisoners_import_TAYHU.xlsx"
            ),
        )
        parser.add_argument(
            "--sheet",
            help="Optional sheet name. Defaults to the first sheet in the workbook.",
        )
        parser.add_argument(
            "--face-employee-no-from",
            type=int,
            help="Inclusive start of face_employee_no range filter.",
        )
        parser.add_argument(
            "--face-employee-no-to",
            type=int,
            help="Inclusive end of face_employee_no range filter.",
        )
        parser.add_argument(
            "--image-root",
            help=(
                "Optional image root directory. If omitted, command searches in MEDIA_ROOT, "
                "xlsx folder, and project root."
            ),
        )
        parser.add_argument(
            "--host",
            default=env("HIK_HOST"),
            help="Device host, e.g. 192.168.88.234",
        )
        parser.add_argument("--username", default=env("HIK_USERNAME", "admin"))
        parser.add_argument("--password", default=env("HIK_PASSWORD"))
        parser.add_argument("--https", action="store_true", default=env("HIK_HTTPS", "0") == "1")
        parser.add_argument("--fdid", default=env("HIK_FDID", "1"))
        parser.add_argument(
            "--door-right",
            default=env("HIK_DOOR_RIGHT", "1"),
            help="Door right value for access permission. Defaults to 1.",
        )
        parser.add_argument(
            "--plan-template-no",
            default=env("HIK_PLAN_TEMPLATE_NO", "1"),
            help="Plan template number for access permission. Defaults to 1.",
        )
        parser.add_argument(
            "--begin-time",
            default=env("HIK_BEGIN_TIME", "2000-01-01T00:00:00"),
        )
        parser.add_argument(
            "--end-time",
            default=env(
                "HIK_END_TIME",
                "2037-12-31T23:59:59",
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Prepare payloads and print summary without sending requests.",
        )
        parser.add_argument(
            "--sleep-seconds",
            type=float,
            default=1.0,
            help="Wait time between prisoners. Defaults to 1 second.",
        )

    def handle(self, *args, **options):
        workbook_path = Path(options["file"])
        if not workbook_path.is_absolute():
            workbook_path = Path(settings.BASE_DIR) / workbook_path

        if not workbook_path.exists():
            raise CommandError(f"XLSX file topilmadi: {workbook_path}")

        if not options["host"]:
            raise CommandError("--host yoki HIK_HOST berilishi kerak")
        if not options["password"] and not options["dry_run"]:
            raise CommandError("--password yoki HIK_PASSWORD berilishi kerak")

        rows = self._read_rows(workbook_path, options.get("sheet"))
        if not rows:
            raise CommandError("Import uchun birorta data row topilmadi.")
        rows = self._filter_rows_by_employee_no_range(
            rows,
            face_employee_no_from=options.get("face_employee_no_from"),
            face_employee_no_to=options.get("face_employee_no_to"),
        )
        if not rows:
            raise CommandError("Berilgan range bo'yicha birorta row topilmadi.")

        self._image_search_roots = self._build_image_search_roots(
            workbook_path=workbook_path,
            image_root=options.get("image_root"),
        )

        base_url = build_base_url(options["host"], options["https"])
        session = None
        if not options["dry_run"]:
            requests.packages.urllib3.disable_warnings()  # type: ignore[attr-defined]
            session = requests.Session()
            session.auth = HTTPDigestAuth(options["username"], options["password"])
            session.headers.update({"Accept": "application/json"})

        users_sent = 0
        faces_sent = 0
        faces_skipped = 0

        self.stdout.write(self.style.SUCCESS(f"Target device: {base_url}"))
        for index, (row_number, row) in enumerate(rows, start=1):
            payload = self._build_faceid_payload(row)
            image_path, image_missing = self._resolve_media_path(row.get("photo"))

            if options["dry_run"]:
                self.stdout.write(
                    self.style.WARNING(
                        f"DRY-RUN row {row_number}: {payload['employee_no']} | {payload['name']}"
                    )
                )
                users_sent += 1
                if image_path:
                    faces_sent += 1
                else:
                    faces_skipped += 1
                continue

            self._add_person(
                session=session,
                base_url=base_url,
                employee_no=payload["employee_no"],
                name=payload["name"],
                gender=payload["gender"],
                door_right=str(options["door_right"]),
                plan_template_no=str(options["plan_template_no"]),
                begin_time=options["begin_time"],
                end_time=options["end_time"],
            )
            self._assign_access(
                session=session,
                base_url=base_url,
                employee_no=payload["employee_no"],
                door_right=str(options["door_right"]),
                plan_template_no=str(options["plan_template_no"]),
            )
            users_sent += 1

            if image_path:
                self._upload_face_by_file(
                    session=session,
                    base_url=base_url,
                    employee_no=payload["employee_no"],
                    image_path=image_path,
                    fdid=options["fdid"],
                )
                faces_sent += 1
            else:
                faces_skipped += 1
                if image_missing:
                    self.stdout.write(
                        self.style.WARNING(
                            f"Row {row_number}: image topilmadi, faqat user info yuborildi."
                        )
                    )

            self.stdout.write(
                self.style.SUCCESS(f"{row_number}: {payload['employee_no']} -> {payload['name']}")
            )

            if index < len(rows) and options["sleep_seconds"] > 0:
                time.sleep(options["sleep_seconds"])

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Users sent: {users_sent}"))
        self.stdout.write(self.style.SUCCESS(f"Faces sent: {faces_sent}"))
        self.stdout.write(self.style.WARNING(f"Faces skipped: {faces_skipped}"))

    def _read_rows(self, workbook_path: Path, requested_sheet: str | None):
        with ZipFile(workbook_path) as archive:
            shared_strings = self._read_shared_strings(archive)
            sheet_name, sheet_xml_path = self._resolve_sheet_path(archive, requested_sheet)
            sheet_xml = ET.fromstring(archive.read(sheet_xml_path))
            sheet_data = sheet_xml.find("a:sheetData", self.EXCEL_NS)
            if sheet_data is None:
                raise CommandError(f"{sheet_name} sheet ichida sheetData topilmadi.")

            rows = list(sheet_data.findall("a:row", self.EXCEL_NS))
            if len(rows) < 2:
                raise CommandError("Excel ichida kamida 2 ta header qatori bo'lishi kerak.")

            field_names = [str(value).strip() for value in self._parse_row(rows[1], shared_strings)]
            results = []
            for row in rows[2:]:
                values = self._parse_row(row, shared_strings)
                mapped = {
                    field_name: (values[index] if index < len(values) else "")
                    for index, field_name in enumerate(field_names)
                    if field_name
                }
                if not any(str(value).strip() for value in mapped.values()):
                    continue
                results.append((int(row.attrib.get("r", "0")), mapped))
            return results

    def _read_shared_strings(self, archive: ZipFile):
        shared_path = "xl/sharedStrings.xml"
        if shared_path not in archive.namelist():
            return []

        root = ET.fromstring(archive.read(shared_path))
        result = []
        for item in root.findall("a:si", self.EXCEL_NS):
            text = "".join(node.text or "" for node in item.findall(".//a:t", self.EXCEL_NS))
            result.append(text)
        return result

    def _resolve_sheet_path(self, archive: ZipFile, requested_sheet: str | None):
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        sheets = workbook.find("a:sheets", self.EXCEL_NS)
        if sheets is None or not list(sheets):
            raise CommandError("Workbook ichida sheet topilmadi.")

        candidates = []
        for sheet in sheets:
            candidates.append(
                (
                    sheet.attrib["name"],
                    sheet.attrib[
                        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
                    ],
                )
            )

        selected_name, selected_id = candidates[0]
        if requested_sheet:
            for name, relation_id in candidates:
                if name == requested_sheet:
                    selected_name, selected_id = name, relation_id
                    break
            else:
                available = ", ".join(name for name, _ in candidates)
                raise CommandError(
                    f"`{requested_sheet}` sheet topilmadi. Mavjud sheetlar: {available}"
                )

        relations = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        target = None
        for relation in relations:
            if relation.attrib.get("Id") == selected_id:
                target = relation.attrib["Target"]
                break
        if not target:
            raise CommandError(f"{selected_name} uchun relationship topilmadi.")

        return selected_name, f"xl/{target}"

    def _parse_row(self, row, shared_strings):
        values = []
        for cell in row.findall("a:c", self.EXCEL_NS):
            cell_type = cell.attrib.get("t")
            value_node = cell.find("a:v", self.EXCEL_NS)
            if value_node is None:
                values.append("")
                continue

            value = value_node.text or ""
            if cell_type == "s":
                value = shared_strings[int(value)]
            values.append(value.strip() if isinstance(value, str) else value)
        return values

    def _build_faceid_payload(self, row):
        employee_no = self._normalize_required(row.get("face_employee_no"), "face_employee_no")
        name = self._normalize_required(row.get("full_name"), "full_name")
        gender = self._parse_face_gender(row.get("gender"))
        return {
            "employee_no": employee_no,
            "name": name,
            "gender": gender,
        }

    def _filter_rows_by_employee_no_range(
        self,
        rows,
        *,
        face_employee_no_from: int | None,
        face_employee_no_to: int | None,
    ):
        if face_employee_no_from is None and face_employee_no_to is None:
            return rows
        if (
            face_employee_no_from is not None
            and face_employee_no_to is not None
            and face_employee_no_from > face_employee_no_to
        ):
            raise CommandError(
                "`--face-employee-no-from` qiymati "
                "`--face-employee-no-to` dan katta bo'lishi mumkin emas."
            )

        filtered_rows = []
        for row_number, row in rows:
            employee_no = self._normalize_required(row.get("face_employee_no"), "face_employee_no")
            try:
                employee_no_value = int(employee_no)
            except ValueError as exc:
                raise CommandError(
                    f"Row {row_number}: range filter uchun face_employee_no son bo'lishi kerak."
                ) from exc

            if face_employee_no_from is not None and employee_no_value < face_employee_no_from:
                continue
            if face_employee_no_to is not None and employee_no_value > face_employee_no_to:
                continue
            filtered_rows.append((row_number, row))
        return filtered_rows

    def _normalize_required(self, value, field_name):
        normalized_value = str(value or "").strip()
        if not normalized_value:
            raise CommandError(f"`{field_name}` bo'sh bo'lishi mumkin emas.")
        return normalized_value

    def _parse_face_gender(self, value):
        raw_value = str(value or "").strip().upper()
        if raw_value in {"MALE", "ERKAK", "M"}:
            return "male"
        if raw_value in {"FEMALE", "AYOL", "F"}:
            return "female"
        return "unknown"

    def _resolve_media_path(self, value):
        raw_value = str(value or "").strip().strip("/").strip()
        if not raw_value:
            return None, False

        raw_path = Path(raw_value)
        basename = raw_path.name
        candidates = []
        for root in self._image_search_roots:
            candidates.append(root / raw_value)
            candidates.append(root / "prisoner" / basename)
            if not raw_path.suffix:
                candidates.extend(
                    root / f"{raw_value}{suffix}" for suffix in self.COMMON_EXTENSIONS
                )
                candidates.extend(
                    root / "prisoner" / f"{basename}{suffix}" for suffix in self.COMMON_EXTENSIONS
                )

        for candidate in candidates:
            if candidate.exists() and candidate.is_file():
                return candidate, False
        return None, True

    def _build_image_search_roots(self, *, workbook_path: Path, image_root: str | None):
        roots = []
        if image_root:
            explicit_root = Path(image_root)
            if not explicit_root.is_absolute():
                explicit_root = Path(settings.BASE_DIR) / explicit_root
            roots.append(explicit_root)

        media_root = getattr(settings, "MEDIA_ROOT", None)
        if media_root:
            roots.append(Path(media_root))
        roots.append(workbook_path.parent)
        roots.append(Path(settings.BASE_DIR))

        unique_roots = []
        seen = set()
        for root in roots:
            normalized_root = root.resolve(strict=False)
            if normalized_root in seen:
                continue
            seen.add(normalized_root)
            unique_roots.append(normalized_root)
        return unique_roots

    def _request_json(self, session, method: str, url: str, payload: dict):
        response = session.request(
            method=method,
            url=url,
            json=payload,
            timeout=200,
            verify=False,
        )
        self.stdout.write(f"{method} {url}")
        self.stdout.write(f"status: {response.status_code}")
        self.stdout.write(f"response: {response.text}")
        response.raise_for_status()
        return response

    def _response_looks_successful(self, response) -> bool:
        if not response.ok:
            return False

        response_text = response.text.lower()
        if "error" in response_text or "failed" in response_text:
            return False

        try:
            payload = response.json()
        except ValueError:
            return True

        status_code = str(payload.get("statusCode", "")).strip()
        sub_status_code = str(payload.get("subStatusCode", "")).strip().lower()
        status_string = str(payload.get("statusString", "")).strip().lower()
        return (
            status_code in {"", "0", "1"}
            and sub_status_code in {"", "ok", "success"}
            and status_string in {"", "ok", "success"}
        )

    def _add_person(
        self,
        session,
        base_url: str,
        employee_no: str,
        name: str,
        gender: str,
        door_right: str,
        plan_template_no: str,
        begin_time: str,
        end_time: str,
    ) -> None:
        payload = {
            "UserInfo": {
                "employeeNo": employee_no,
                "name": name,
                "userType": "normal",
                "doorRight": door_right,
                "RightPlan": [
                    {
                        "doorNo": int(door_right),
                        "planTemplateNo": plan_template_no,
                    }
                ],
                "gender": gender,
                "localUIRight": False,
                "userVerifyMode": "",
                "Valid": {
                    "enable": True,
                    "beginTime": begin_time,
                    "endTime": end_time,
                    "timeType": "local",
                },
            }
        }
        self._request_json(session, "POST", f"{base_url}{USER_INFO_ENDPOINT}", payload)

    def _assign_access(
        self,
        session,
        base_url: str,
        employee_no: str,
        door_right: str,
        plan_template_no: str,
    ) -> None:
        payload = {
            "UserRightPlan": {
                "employeeNo": employee_no,
                "doorRight": door_right,
                "planTemplateNo": plan_template_no,
            }
        }
        errors = []
        for endpoint in ACCESS_PERMISSION_ENDPOINTS:
            response = session.post(
                f"{base_url}{endpoint}",
                json=payload,
                timeout=200,
                verify=False,
            )
            self.stdout.write(f"POST {base_url}{endpoint}")
            self.stdout.write(f"ACCESS status: {response.status_code}")
            self.stdout.write(f"ACCESS response: {response.text}")

            if self._response_looks_successful(response):
                return

            errors.append(f"{endpoint} -> {response.status_code}")

        self.stdout.write(
            self.style.WARNING(
                "Access permission endpointlari ishlamadi, lekin import davom etdi. "
                "Device alohida access endpointni qo'llamayapti bo'lishi mumkin. "
                "Sinab ko'rilgan endpointlar: " + ", ".join(errors)
            )
        )
        return

    def _upload_face_by_file(
        self,
        session,
        base_url: str,
        employee_no: str,
        image_path: Path,
        fdid: str,
    ) -> None:
        mime_type, _ = mimetypes.guess_type(image_path.name)
        if mime_type is None:
            mime_type = "image/jpeg"

        face_meta = {
            "faceLibType": "blackFD",
            "FDID": fdid,
            "FPID": employee_no,
        }

        with image_path.open("rb") as image_file:
            image_bytes = image_file.read()

        for image_field_name in ("FaceImage", "img"):
            files = {
                "FaceDataRecord": (None, json.dumps(face_meta), "application/json"),
                image_field_name: (image_path.name, image_bytes, mime_type),
            }
            response = session.post(
                f"{base_url}{FACE_DATA_ENDPOINT}",
                files=files,
                timeout=200,
                verify=False,
            )
            self.stdout.write(f"POST {base_url}{FACE_DATA_ENDPOINT}")
            self.stdout.write(f"image_field_name: {image_field_name}")
            self.stdout.write(f"status: {response.status_code}")
            self.stdout.write(f"response: {response.text}")

            if response.ok and "error" not in response.text.lower():
                return

        raise CommandError("Face upload failed with both multipart field names: FaceImage and img")
