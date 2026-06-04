from __future__ import annotations

from collections.abc import Iterable
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from django.http import HttpResponse
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext as _

from apps.prisoners.api.v1.GUINDash.services import get_translated_attr
from apps.prisoners.models import Prisoner

SHEET_NAME = "Mahkumlar"
HEADER_ROW_INDEX = 4


def build_prisoner_excel_response(
    *,
    queryset: Iterable[Prisoner],
    summary: dict[str, int],
    requested_by_role: str | None = None,
) -> HttpResponse:
    workbook = _build_workbook_bytes(
        title=_("Mahkumlar ro'yxati"),
        subtitle=_("Yuklab olingan vaqt: %(generated_at)s | Rol: %(role)s")
        % {
            "generated_at": timezone.localtime().strftime("%Y-%m-%d %H:%M"),
            "role": requested_by_role or _("Noma'lum"),
        },
        summary_text=_("Jami: %(total)s | Erkaklar: %(men)s | Ayollar: %(women)s")
        % {
            "total": summary.get("prisoners_count", 0),
            "men": summary.get("men_count", 0),
            "women": summary.get("women_count", 0),
        },
        data_rows=[_build_data_row(prisoner) for prisoner in queryset],
    )

    filename = _build_filename(requested_by_role=requested_by_role)
    response = HttpResponse(
        workbook,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def _build_filename(*, requested_by_role: str | None = None) -> str:
    role_part = slugify((requested_by_role or "user").replace("_", "-")) or "user"
    timestamp = timezone.localtime().strftime("%Y%m%d-%H%M")
    return f"prisoners-{role_part}-{timestamp}.xlsx"


def _build_data_row(prisoner: Prisoner) -> list[str]:
    return [
        str(prisoner.id),
        prisoner.full_name or "",
        _format_date(prisoner.birth_date),
        _translated_name(prisoner.colony),
        _translated_name(prisoner.place_object),
        _format_date(prisoner.date_of_sentencing),
        prisoner.passport_id or "",
        _translated_name(prisoner.status),
    ]


def _translated_name(instance) -> str:
    if instance is None:
        return ""
    return str(get_translated_attr(instance, "name") or "")


def _format_date(value) -> str:
    if not value:
        return ""
    return value.strftime("%Y-%m-%d")


def _build_workbook_bytes(
    *,
    title: str,
    subtitle: str,
    summary_text: str,
    data_rows: list[list[str]],
) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _content_types_xml())
        archive.writestr("_rels/.rels", _root_rels_xml())
        archive.writestr("docProps/app.xml", _app_xml())
        archive.writestr("docProps/core.xml", _core_xml())
        archive.writestr("xl/workbook.xml", _workbook_xml())
        archive.writestr("xl/_rels/workbook.xml.rels", _workbook_rels_xml())
        archive.writestr("xl/styles.xml", _styles_xml())
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            _worksheet_xml(
                title=title,
                subtitle=subtitle,
                summary_text=summary_text,
                data_rows=data_rows,
            ),
        )
    return buffer.getvalue()


def _worksheet_xml(
    *, title: str, subtitle: str, summary_text: str, data_rows: list[list[str]]
) -> str:
    headers = [
        _("ID"),
        _("F.I.O"),
        _("Tug'ilgan sana"),
        _("Koloniya"),
        _("Shartnoma obyekti"),
        _("Jazo boshlangan sana"),
        _("Pasport seriyasi"),
        _("Status"),
    ]
    total_columns = len(headers)
    last_column = _column_letter(total_columns)
    data_end_row = HEADER_ROW_INDEX + max(len(data_rows), 1)

    rows = [
        _worksheet_row(1, [(1, title, 1)]),
        _worksheet_row(2, [(1, subtitle, 2)]),
        _worksheet_row(3, [(1, summary_text, 2)]),
        _worksheet_row(
            HEADER_ROW_INDEX,
            [(index, header, 3) for index, header in enumerate(headers, start=1)],
        ),
    ]

    for row_offset, values in enumerate(data_rows, start=HEADER_ROW_INDEX + 1):
        rows.append(
            _worksheet_row(
                row_offset,
                [(index, value, 4) for index, value in enumerate(values, start=1)],
            )
        )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetViews>"
        '<sheetView workbookViewId="0">'
        f'<pane ySplit="{HEADER_ROW_INDEX}" topLeftCell="A{HEADER_ROW_INDEX + 1}" '
        'activePane="bottomLeft" state="frozen"/>'
        "</sheetView>"
        "</sheetViews>"
        '<sheetFormatPr defaultRowHeight="18"/>'
        "<cols>"
        '<col min="1" max="1" width="10" customWidth="1"/>'
        '<col min="2" max="2" width="32" customWidth="1"/>'
        '<col min="3" max="3" width="16" customWidth="1"/>'
        '<col min="4" max="4" width="18" customWidth="1"/>'
        '<col min="5" max="5" width="32" customWidth="1"/>'
        '<col min="6" max="6" width="18" customWidth="1"/>'
        '<col min="7" max="7" width="26" customWidth="1"/>'
        '<col min="8" max="8" width="20" customWidth="1"/>'
        "</cols>"
        f"<sheetData>{''.join(rows)}</sheetData>"
        '<mergeCells count="3">'
        f'<mergeCell ref="A1:{last_column}1"/>'
        f'<mergeCell ref="A2:{last_column}2"/>'
        f'<mergeCell ref="A3:{last_column}3"/>'
        "</mergeCells>"
        f'<autoFilter ref="A{HEADER_ROW_INDEX}:{last_column}{data_end_row}"/>'
        "</worksheet>"
    )


def _worksheet_row(row_number: int, values: list[tuple[int, str, int]]) -> str:
    cells = [
        _worksheet_cell(
            reference=f"{_column_letter(column_index)}{row_number}",
            value=value,
            style_index=style_index,
        )
        for column_index, value, style_index in values
    ]
    return f'<row r="{row_number}">{"".join(cells)}</row>'


def _worksheet_cell(*, reference: str, value: str, style_index: int) -> str:
    return (
        f'<c r="{reference}" t="inlineStr" s="{style_index}">'
        f'<is><t xml:space="preserve">{escape(value)}</t></is>'
        "</c>"
    )


def _column_letter(index: int) -> str:
    result = ""
    current = index
    while current > 0:
        current, remainder = divmod(current - 1, 26)
        result = chr(65 + remainder) + result
    return result


def _content_types_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/docProps/app.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        '<Override PartName="/docProps/core.xml" '
        'ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>"
    )


def _root_rels_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/package/2006/relationships/'
        'metadata/core-properties" '
        'Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
        'extended-properties" '
        'Target="docProps/app.xml"/>'
        "</Relationships>"
    )


def _workbook_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>"
        f'<sheet name="{escape(SHEET_NAME)}" sheetId="1" r:id="rId1"/>'
        "</sheets>"
        "</workbook>"
    )


def _workbook_rels_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
        "</Relationships>"
    )


def _styles_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="3">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="16"/><color rgb="FF1F2937"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        "</fonts>"
        '<fills count="4">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid">'
        '<fgColor rgb="FFF3F4F6"/><bgColor rgb="FFF3F4F6"/>'
        "</patternFill></fill>"
        '<fill><patternFill patternType="solid">'
        '<fgColor rgb="FF10B981"/><bgColor rgb="FF10B981"/>'
        "</patternFill></fill>"
        "</fills>"
        '<borders count="2">'
        "<border><left/><right/><top/><bottom/><diagonal/></border>"
        "<border>"
        '<left style="thin"><color auto="1"/></left>'
        '<right style="thin"><color auto="1"/></right>'
        '<top style="thin"><color auto="1"/></top>'
        '<bottom style="thin"><color auto="1"/></bottom>'
        "<diagonal/>"
        "</border>"
        "</borders>"
        '<cellStyleXfs count="1">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'
        "</cellStyleXfs>"
        '<cellXfs count="5">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" '
        'xfId="0" applyFont="1" applyAlignment="1">'
        '<alignment horizontal="left" vertical="center"/>'
        "</xf>"
        '<xf numFmtId="0" fontId="0" fillId="2" borderId="1" xfId="0" '
        'applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment horizontal="left" vertical="center"/>'
        "</xf>"
        '<xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" '
        'applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment horizontal="center" vertical="center"/>'
        "</xf>"
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" '
        'xfId="0" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="center" wrapText="1"/>'
        "</xf>"
        "</cellXfs>"
        '<cellStyles count="1">'
        '<cellStyle name="Normal" xfId="0" builtinId="0"/>'
        "</cellStyles>"
        "</styleSheet>"
    )


def _app_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        "<Properties "
        'xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        "<Application>Cursor</Application>"
        "</Properties>"
    )


def _core_xml() -> str:
    created = timezone.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    title = _("Mahkumlar ro'yxati")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        "<cp:coreProperties "
        'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{escape(title)}</dc:title>"
        "<dc:creator>Cursor</dc:creator>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{created}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{created}</dcterms:modified>'
        "</cp:coreProperties>"
    )
