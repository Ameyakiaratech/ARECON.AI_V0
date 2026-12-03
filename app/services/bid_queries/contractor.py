"""Builds the contractor pre-bid query workbook from the bundled template.

The output keeps the layout, fonts, borders and print setup of "PRE-BID QUERIES BY VENDORS". Only the
values are written. Every submission produces a new file; nothing is stored on the server.
"""

import io
import math
import re
from copy import copy
from datetime import UTC, datetime
from pathlib import Path

import openpyxl
from openpyxl.cell.cell import Cell
from openpyxl.worksheet.worksheet import Worksheet

from app.schemas.bid_query import ContractorQueryRequest

TEMPLATE_PATH = Path(__file__).parent / "templates" / "contractor_prebid_template.xlsx"

FIRST_QUERY_ROW = 8  # first data row in the template; row 6 is the table header
TEMPLATE_LAST_ROW = 24  # rows 8 to 24 are pre-formatted in the template
CHARS_PER_LINE = {"B": 36, "C": 26, "D": 34, "E": 40, "F": 54}  # approximate text width of each column
LINE_HEIGHT = 15.0
MIN_ROW_HEIGHT = 30.0
_UNSAFE_FILENAME = re.compile(r"[^A-Za-z0-9 _.-]+")


def build_filename(vendor_name: str, now: datetime | None = None) -> str:
    """A readable, file-system-safe name such as 'PRE-BID QUERIES - Acme Builders - 20261016-101500.xlsx'."""
    moment = (now or datetime.now(UTC)).strftime("%Y%m%d-%H%M%S")
    vendor = _UNSAFE_FILENAME.sub("_", vendor_name).strip(" ._")[:60] or "Vendor"
    return f"PRE-BID QUERIES - {vendor} - {moment}.xlsx"


def _write_text(cell: Cell, value: str) -> None:
    """Writes text as text. A value such as '=1+1' or '+cmd' must never become an Excel formula."""
    cell.value = value
    cell.data_type = "s"


def _copy_row_style(sheet: Worksheet, source_row: int, target_row: int) -> None:
    for column in range(1, 8):
        source = sheet.cell(row=source_row, column=column)
        target = sheet.cell(row=target_row, column=column)
        target.font = copy(source.font)
        target.border = copy(source.border)
        target.fill = copy(source.fill)
        target.alignment = copy(source.alignment)
        target.number_format = source.number_format
        target.protection = copy(source.protection)


def _estimated_height(values: dict[str, str]) -> float:
    lines = 1
    for column, text in values.items():
        width = CHARS_PER_LINE[column]
        wrapped = sum(max(1, math.ceil(len(part) / width)) for part in text.split("\n")) if text else 1
        lines = max(lines, wrapped)
    return max(MIN_ROW_HEIGHT, LINE_HEIGHT * lines + 6)


def build_contractor_workbook(request: ContractorQueryRequest) -> bytes:
    """Returns the .xlsx bytes for one contractor query submission."""
    workbook = openpyxl.load_workbook(TEMPLATE_PATH)
    sheet = workbook["PRE-BID QUERY"]

    _write_text(sheet["A1"], f"Project\t: {request.project_name}")
    _write_text(sheet["B2"], request.client_name)
    _write_text(sheet["B3"], request.work_name)
    _write_text(sheet["C4"], request.vendor_name)

    for index, item in enumerate(request.queries):
        row = FIRST_QUERY_ROW + index
        if row > TEMPLATE_LAST_ROW:
            _copy_row_style(sheet, FIRST_QUERY_ROW, row)

        sheet.cell(row=row, column=1).value = index + 1
        values = {
            "B": item.description,
            "C": item.topic,
            "D": item.reference,
            "E": item.tender_text,
            "F": item.query,
        }
        for column, text in values.items():
            cell = sheet[f"{column}{row}"]
            if text:
                _write_text(cell, text)
            else:
                cell.value = None
        sheet.row_dimensions[row].height = _estimated_height(values)

    workbook.properties.creator = "Arecon"
    workbook.properties.title = f"Pre-bid queries - {request.vendor_name}"

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
