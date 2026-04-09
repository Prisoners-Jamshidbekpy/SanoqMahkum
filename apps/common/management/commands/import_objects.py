from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from apps.common.models import Colony, Object, ObjectType

XML_NS = {
    "a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
DEFAULT_FILE_PATH = Path("apps/common/management/commands/object_import.xlsx")
DEFAULT_OBJECT_TYPE_NAME = "Shartnoma obyektida"


class Command(BaseCommand):
    help = (
        "Import objects from an XLSX file, resolve colony by name, "
        "and attach all rows to one object type."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default=str(DEFAULT_FILE_PATH),
            help="XLSX file path. Defaults to apps/common/management/commands/object_import.xlsx.",
        )
        parser.add_argument(
            "--object-type",
            default=DEFAULT_OBJECT_TYPE_NAME,
            help="Object type name used for every imported row.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate the file and print what would be imported without saving.",
        )

    def handle(self, *args, **options):
        file_path = Path(options["file"])
        if not file_path.exists():
            raise CommandError(f"Fayl topilmadi: {file_path}")

        rows = list(self._read_excel_rows(file_path))
        if len(rows) < 5:
            raise CommandError("Excel faylda yetarli qator yo'q.")

        headers = rows[2]
        data_rows = rows[4:]
        object_type = self._get_or_create_object_type(options["object_type"], options["dry_run"])

        created = 0
        updated = 0
        skipped = 0
        errors: list[str] = []

        with transaction.atomic():
            for row_number, row in enumerate(data_rows, start=5):
                if not any(value for value in row):
                    continue

                try:
                    payload = self._build_payload(headers, row, object_type)
                    obj, is_created = Object._default_manager.update_or_create(
                        unique_id=payload["unique_id"],
                        defaults=payload,
                    )
                except CommandError as exc:
                    skipped += 1
                    errors.append(f"{row_number}-qator: {exc}")
                    continue

                created += int(is_created)
                updated += int(not is_created)
                action = (
                    "DRY-RUN" if options["dry_run"] else ("Created" if is_created else "Updated")
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"{action}: {obj.unique_id} | {obj.name} | colony={obj.colony.name}"
                    )
                )

            if options["dry_run"]:
                transaction.set_rollback(True)

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))
        self.stdout.write(self.style.WARNING(f"Skipped: {skipped}"))
        if errors:
            self.stdout.write("")
            for error in errors:
                self.stdout.write(self.style.ERROR(error))

    def _build_payload(
        self,
        headers: tuple[str | None, ...],
        row: tuple[str | None, ...],
        object_type: ObjectType,
    ) -> dict:
        raw = {
            str(headers[index]).strip(): self._normalize_cell(row[index])
            for index in range(min(len(headers), len(row)))
            if headers[index]
        }

        colony_name = raw.get("colony")
        if not colony_name:
            raise CommandError("`colony` bo'sh.")

        colony = self._get_colony_by_name(colony_name)

        unique_id = self._parse_unique_id(raw.get("unique_id"))
        capacity = self._parse_capacity(raw.get("capacity"))

        name_uz = raw.get("name_uz") or raw.get("name")
        if not name_uz:
            raise CommandError("`name` yoki `name_uz` bo'sh.")

        name_uz_cyrl = raw.get("name_uz_cyrl") or name_uz
        name_ru = raw.get("name_ru") or name_uz

        addition_info_uz = raw.get("addition_info_uz") or raw.get("addition_info") or ""
        addition_info_uz_cyrl = raw.get("addition_info_uz_cyrl") or addition_info_uz
        addition_info_ru = raw.get("addition_info_ru") or addition_info_uz

        return {
            "colony": colony,
            "object_type": object_type,
            "name": name_uz,
            "name_uz": name_uz,
            "name_uz_cyrl": name_uz_cyrl,
            "name_ru": name_ru,
            "addition_info": addition_info_uz,
            "addition_info_uz": addition_info_uz,
            "addition_info_uz_cyrl": addition_info_uz_cyrl,
            "addition_info_ru": addition_info_ru,
            "unique_id": unique_id,
            "capacity": capacity,
        }

    def _get_colony_by_name(self, colony_name: str) -> Colony:
        normalized_name = colony_name.strip()
        queryset = Colony._default_manager.select_related("province", "province__region").filter(
            Q(name=normalized_name)
            | Q(name_uz=normalized_name)
            | Q(name_uz_cyrl=normalized_name)
            | Q(name_ru=normalized_name)
        )

        count = queryset.count()
        if count == 0:
            raise CommandError(f"Colony topilmadi: `{normalized_name}`")
        if count > 1:
            raise CommandError(f"Bir nechta colony topildi: `{normalized_name}`")
        return queryset.get()

    def _get_or_create_object_type(self, type_name: str, dry_run: bool) -> ObjectType:
        normalized_name = type_name.strip()
        queryset = ObjectType._default_manager.filter(
            Q(name=normalized_name)
            | Q(name_uz=normalized_name)
            | Q(name_uz_cyrl=normalized_name)
            | Q(name_ru=normalized_name)
        )

        if queryset.exists():
            return queryset.first()

        if dry_run:
            return ObjectType(
                name=normalized_name,
                name_uz=normalized_name,
                name_uz_cyrl=normalized_name,
                name_ru=normalized_name,
            )

        object_type, _created = ObjectType._default_manager.get_or_create(
            name=normalized_name,
            defaults={
                "name_uz": normalized_name,
                "name_uz_cyrl": normalized_name,
                "name_ru": normalized_name,
                "addition_info": "",
                "addition_info_uz": "",
                "addition_info_uz_cyrl": "",
                "addition_info_ru": "",
            },
        )
        return object_type

    def _parse_unique_id(self, value: str | None) -> int:
        if not value:
            raise CommandError("`unique_id` bo'sh.")

        try:
            unique_id = int(value)
        except (TypeError, ValueError) as exc:
            raise CommandError(f"`unique_id` noto'g'ri: {value}") from exc

        if not 100000 <= unique_id <= 999999:
            raise CommandError("Object unique_id 6 xonali bo'lishi kerak.")
        return unique_id

    def _parse_capacity(self, value: str | None) -> int:
        if not value:
            raise CommandError("`capacity` bo'sh.")

        try:
            capacity = int(value)
        except (TypeError, ValueError) as exc:
            raise CommandError(f"`capacity` noto'g'ri: {value}") from exc

        if capacity <= 100:
            raise CommandError("`capacity` 100 dan katta bo'lishi kerak.")
        return capacity

    def _normalize_cell(self, value):
        if value is None:
            return None
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value).strip()

    def _read_excel_rows(self, file_path: Path):
        with ZipFile(file_path) as archive:
            shared_strings = self._read_shared_strings(archive)
            sheet_name, sheet_path = self._get_first_sheet_info(archive)
            self.stdout.write(self.style.HTTP_INFO(f"Sheet: {sheet_name}"))
            sheet_root = ET.fromstring(archive.read(sheet_path))
            for row in sheet_root.findall(".//a:sheetData/a:row", XML_NS):
                yield tuple(
                    self._read_cell(cell, shared_strings) for cell in row.findall("a:c", XML_NS)
                )

    def _read_shared_strings(self, archive: ZipFile) -> list[str]:
        if "xl/sharedStrings.xml" not in archive.namelist():
            return []

        shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
        values: list[str] = []
        for item in shared_root.findall("a:si", XML_NS):
            text = "".join(text_node.text or "" for text_node in item.findall(".//a:t", XML_NS))
            values.append(text)
        return values

    def _get_first_sheet_info(self, archive: ZipFile) -> tuple[str, str]:
        workbook_root = ET.fromstring(archive.read("xl/workbook.xml"))
        sheets = workbook_root.find("a:sheets", XML_NS)
        first_sheet = sheets.findall("a:sheet", XML_NS)[0]
        sheet_name = first_sheet.attrib["name"]
        relationship_id = first_sheet.attrib[
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        ]

        relationships_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        for relation in relationships_root:
            if relation.attrib.get("Id") == relationship_id:
                target = relation.attrib["Target"]
                return sheet_name, f"xl/{target.lstrip('/')}"

        raise CommandError("Excel ichidan worksheet topilmadi.")

    def _read_cell(self, cell: ET.Element, shared_strings: list[str]):
        cell_type = cell.attrib.get("t")
        value = cell.find("a:v", XML_NS)
        if value is None or value.text is None:
            return None
        if cell_type == "s":
            return shared_strings[int(value.text)]
        return value.text
