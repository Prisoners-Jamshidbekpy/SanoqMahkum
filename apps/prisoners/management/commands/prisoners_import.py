from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import ClassVar
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.attendance.models import AttendanceObject, AttendancePrisoner
from apps.base.choices import Gender
from apps.common.models import Colony, Object, Province, Region
from apps.prisoners.models import Prisoner, PrisonerStatus


class Command(BaseCommand):
    help = (
        "Import prisoners from the bundled XLSX file, attach them to "
        "region/province/colony/object, and create attendance assignments when possible."
    )

    DEFAULT_FILE: ClassVar = Path("apps/prisoners/management/prisoners_import_TAYHU.xlsx")
    EXCEL_NS: ClassVar = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    COMMON_EXTENSIONS: ClassVar = (".jpg", ".jpeg", ".png", ".webp")
    EXCEL_EPOCH: ClassVar = datetime(1899, 12, 30)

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
            "--dry-run",
            action="store_true",
            help="Validate and parse rows without saving anything.",
        )

    def handle(self, *args, **options):
        workbook_path = Path(options["file"])
        if not workbook_path.is_absolute():
            workbook_path = Path(settings.BASE_DIR) / workbook_path

        if not workbook_path.exists():
            raise CommandError(f"XLSX file topilmadi: {workbook_path}")

        rows = self._read_rows(workbook_path, options.get("sheet"))
        if not rows:
            raise CommandError("Import uchun birorta data row topilmadi.")

        created = 0
        updated = 0
        attendance_created = 0
        skipped_photos = 0

        with transaction.atomic():
            for row_number, row in rows:
                prisoner, was_created, attendance_was_created, photo_missing = self._import_row(row)
                created += int(was_created)
                updated += int(not was_created)
                attendance_created += int(attendance_was_created)
                skipped_photos += int(photo_missing)

                self.stdout.write(
                    self.style.SUCCESS(
                        f"{row_number}: {prisoner.full_name} -> "
                        f"{prisoner.region} / {prisoner.province} / "
                        f"{prisoner.colony} / {prisoner.place_object}"
                    )
                )

            if options["dry_run"]:
                transaction.set_rollback(True)

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created prisoners: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated prisoners: {updated}"))
        self.stdout.write(
            self.style.SUCCESS(f"Created attendance assignments: {attendance_created}")
        )
        if skipped_photos:
            self.stdout.write(
                self.style.WARNING(
                    f"Photo topilmagani uchun bo'sh qoldirilgan rowlar: {skipped_photos}"
                )
            )
        if options["dry_run"]:
            self.stdout.write(self.style.WARNING("Dry-run yoqilgan: hech narsa saqlanmadi."))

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

    def _import_row(self, row):
        region = self._resolve_region(row["region"])
        province = self._resolve_province(row["province"], region)
        colony = self._resolve_colony(row["colony"], province)
        place_object = self._resolve_object(row["place_object"], colony)
        birth_date = self._parse_date(row["birth_date"], "birth_date")
        sentencing_date = self._parse_date(row["date_of_sentencing"], "date_of_sentencing")
        gender = self._parse_gender(row["gender"])
        photo_name, photo_missing = self._resolve_media_name(row.get("photo"))
        status = self._resolve_status(row.get("status"))

        defaults = {
            "first_name": row["first_name"].strip(),
            "last_name": row["last_name"].strip(),
            "father_name": row["father_name"].strip(),
            "gender": gender,
            "region": region,
            "province": province,
            "colony": colony,
            "place_object": place_object,
            "date_of_sentencing": sentencing_date,
            "face_employee_no": self._normalize_optional_value(row.get("face_employee_no")),
            "active_prisoner": True,
        }
        if status:
            defaults["status"] = status
        if photo_name:
            defaults["photo"] = photo_name
            defaults["faceid_photo"] = photo_name

        prisoner, created = Prisoner._default_manager.update_or_create(
            full_name=row["full_name"].strip(),
            birth_date=birth_date,
            defaults=defaults,
        )

        attendance_created = False
        attendance_object = AttendanceObject.objects.filter(
            region=region,
            colony=colony,
            object=place_object,
        ).first()
        if attendance_object:
            _, attendance_created = AttendancePrisoner.objects.get_or_create(
                attendance_object=attendance_object,
                prisoner=prisoner,
            )

        return prisoner, created, attendance_created, photo_missing

    def _resolve_region(self, value):
        region = Region._default_manager.filter(name__iexact=value.strip()).first()
        if not region:
            raise CommandError(f"Mintaqa topilmadi: {value}")
        return region

    def _resolve_province(self, value, region):
        province = Province._default_manager.filter(
            name__iexact=value.strip(),
            region=region,
        ).first()
        if not province:
            raise CommandError(f"Tuman/Viloyat topilmadi: {value} (region={region})")
        return province

    def _resolve_colony(self, value, province):
        colony = Colony._default_manager.filter(
            name__iexact=value.strip(),
            province=province,
        ).first()
        if not colony:
            raise CommandError(f"Koloniya topilmadi: {value} (province={province})")
        return colony

    def _resolve_object(self, value, colony):
        place_object = Object._default_manager.filter(
            name__iexact=value.strip(),
            colony=colony,
        ).first()
        if not place_object:
            raise CommandError(f"Obyekt topilmadi: {value} (colony={colony})")
        return place_object

    def _parse_date(self, value, field_name):
        raw_value = (value or "").strip()
        if not raw_value:
            raise CommandError(f"`{field_name}` bo'sh bo'lishi mumkin emas.")

        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(raw_value, fmt).date()
            except ValueError:
                continue

        try:
            serial_value = float(raw_value)
        except ValueError:
            serial_value = None
        if serial_value is not None and serial_value >= 1:
            return (self.EXCEL_EPOCH + timedelta(days=serial_value)).date()

        raise CommandError(f"`{field_name}` sana formati noto'g'ri: {raw_value}")

    def _parse_gender(self, value):
        raw_value = (value or "").strip().upper()
        if raw_value in {Gender.MALE, "ERKAK", "M"}:
            return Gender.MALE
        if raw_value in {Gender.FEMALE, "AYOL", "F"}:
            return Gender.FEMALE
        raise CommandError(f"Qo'llab-quvvatlanmagan gender qiymati: {value}")

    def _resolve_status(self, value):
        normalized_value = self._normalize_optional_value(value)
        if not normalized_value:
            return None

        status = PrisonerStatus._default_manager.filter(name__iexact=normalized_value).first()
        if not status:
            raise CommandError(f"PrisonerStatus topilmadi: {value}")
        return status

    def _normalize_optional_value(self, value):
        normalized_value = str(value or "").strip()
        return normalized_value or None

    def _resolve_media_name(self, value):
        raw_value = (value or "").strip().strip("/").strip()
        if not raw_value:
            return "", False

        media_root = Path(settings.MEDIA_ROOT)
        candidates = [media_root / raw_value]
        raw_path = Path(raw_value)
        if raw_path.suffix:
            pass
        else:
            candidates.extend(
                media_root / f"{raw_value}{suffix}" for suffix in self.COMMON_EXTENSIONS
            )

        for candidate in candidates:
            if candidate.exists() and candidate.is_file():
                return str(candidate.relative_to(media_root)), False

        return "", True
