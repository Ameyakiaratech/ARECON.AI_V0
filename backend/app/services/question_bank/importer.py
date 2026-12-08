"""Imports the approved question workbook (sheet 'Questions') into structured question specs."""

import io
from dataclasses import dataclass
from typing import Any

import openpyxl

from app.core.errors import ValidationFailedError
from app.models.domain import QuestionSource, QuestionSpec
from app.services.question_bank.answer_types import infer_answer_type

SHEET_NAME = "Questions"
COL_ID = "ID"
COL_DOMAIN = "Domain"
COL_QUESTION = "Question"
COL_SECTION = "Section / Clause (as stated in report)"
REQUIRED_COLUMNS = (COL_ID, COL_DOMAIN, COL_QUESTION, COL_SECTION)
REFERENCE_PREFIX = "Page - "


@dataclass(frozen=True)
class ImportedBank:
    questions: list[QuestionSpec]
    reference_pages: dict[str, dict[str, int]]  # question_id -> {document name: page}


def _cell(row: tuple[Any, ...], index: int) -> str:
    if index >= len(row) or row[index] is None:
        return ""
    return str(row[index]).strip()


def parse_question_workbook(data: bytes) -> ImportedBank:
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises several exception types for bad files
        raise ValidationFailedError("file is not a readable .xlsx workbook") from exc
    try:
        sheet = workbook[SHEET_NAME] if SHEET_NAME in workbook.sheetnames else workbook.worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        header = next(rows, None)
        if not header:
            raise ValidationFailedError("question workbook is empty")
        columns = {str(name).strip(): idx for idx, name in enumerate(header) if name}
        missing = [name for name in REQUIRED_COLUMNS if name not in columns]
        if missing:
            raise ValidationFailedError("question workbook is missing columns", details={"missing": missing})

        reference_columns = {
            name[len(REFERENCE_PREFIX) :]: idx
            for name, idx in columns.items()
            if name.startswith(REFERENCE_PREFIX)
        }
        questions: list[QuestionSpec] = []
        reference_pages: dict[str, dict[str, int]] = {}
        errors: list[str] = []
        seen: set[str] = set()
        for row_number, row in enumerate(rows, start=2):
            if all(not _cell(row, idx) for idx in columns.values()):
                continue
            question_id = _cell(row, columns[COL_ID])
            domain = _cell(row, columns[COL_DOMAIN])
            question = _cell(row, columns[COL_QUESTION])
            section = _cell(row, columns[COL_SECTION])
            row_errors = [
                label
                for label, value in (
                    ("ID", question_id),
                    ("Domain", domain),
                    ("Question", question),
                    ("Section", section),
                )
                if not value
            ]
            if row_errors:
                errors.append(f"row {row_number}: missing {', '.join(row_errors)}")
                continue
            if question_id in seen:
                errors.append(f"row {row_number}: duplicate ID {question_id}")
                continue
            seen.add(question_id)
            questions.append(
                QuestionSpec(
                    question_id=question_id,
                    question=question,
                    domain=domain,
                    section=section,
                    answer_type=infer_answer_type(question),
                    source=QuestionSource.DATASET,
                )
            )
            pages = {}
            for document, idx in reference_columns.items():
                raw_page = _cell(row, idx)
                if raw_page.isdigit():
                    pages[document] = int(raw_page)
            reference_pages[question_id] = pages
    finally:
        workbook.close()

    if errors:
        raise ValidationFailedError("question workbook has errors", details={"errors": errors[:50]})
    if not questions:
        raise ValidationFailedError("question workbook contains no questions")
    return ImportedBank(questions=questions, reference_pages=reference_pages)
