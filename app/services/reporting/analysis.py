"""Analysis reports: the full question-level analysis as an Excel workbook and as JSON.

These sit next to the formatted report in the tender's output folder, so reviewers can filter every
answer, its citation, its checks and its review history.
"""

import io
import json
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.models.domain import AnswerRecord, SectionSummary
from app.services.reporting.model import ReportModel
from app.services.reporting.theme import PALETTE, STATUS_FILL, STATUS_LABELS, Status

ANSWER_COLUMNS = [
    ("Question ID", 12),
    ("Domain", 28),
    ("Section", 34),
    ("Question", 60),
    ("Status", 13),
    ("Answer", 40),
    ("Source document and page", 42),
    ("Question source", 14),
    ("Flagged", 10),
    ("Flag reason", 44),
    ("Reviewer corrected", 14),
    ("Reviewed by", 16),
    ("Reviewed at", 20),
    ("Excluded from report", 14),
    ("Attempts", 10),
]


def _answer_status(answer: AnswerRecord) -> Status:
    if answer.status.value == "not_found":
        return Status.NOT_FOUND
    if answer.reviewer_corrected or (answer.flagged and answer.reviewed_at is not None):
        return Status.REVIEWED
    return Status.VERIFIED


def _source(answer: AnswerRecord) -> str:
    return "; ".join(f"{c.document_name}, p. {c.page}" for c in answer.citations)


def _answer_row(answer: AnswerRecord) -> list[Any]:
    status = _answer_status(answer)
    verified = status != Status.NOT_FOUND
    return [
        answer.question_id,
        answer.domain,
        answer.section,
        answer.question,
        STATUS_LABELS[status],
        answer.value if verified and answer.value else "Not found in tender documents",
        _source(answer) if verified else "-",
        answer.source.value,
        "yes" if answer.flagged else "no",
        answer.flag_reason,
        "yes" if answer.reviewer_corrected else "no",
        answer.reviewed_by or "",
        answer.reviewed_at.isoformat() if answer.reviewed_at else "",
        "yes" if answer.excluded else "no",
        answer.attempts,
    ]


def _header(sheet: Any, columns: list[tuple[str, int]]) -> None:
    for index, (title, width) in enumerate(columns, start=1):
        cell = sheet.cell(row=1, column=index, value=title)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=PALETTE.navy.lstrip("#"))
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(columns))}1"


def build_analysis_workbook(
    model: ReportModel, answers: list[AnswerRecord], summaries: list[SectionSummary]
) -> bytes:
    workbook = openpyxl.Workbook()

    overview = workbook.active
    overview.title = "Overview"
    dashboard = model.dashboard
    rows = [
        ("Tender", model.tender_name),
        ("Tender reference", model.control.tender_reference),
        ("Report version", model.control.report_version),
        ("Question bank version", model.control.question_bank_version or ""),
        ("Source documents", ", ".join(model.control.source_documents)),
        ("Approved by", model.control.approved_by),
        ("Approved at", model.control.approved_at.isoformat() if model.control.approved_at else ""),
        ("Questions", dashboard.total_questions),
        ("Answered", dashboard.answered),
        ("Not found", dashboard.not_found),
        ("Reviewed", dashboard.reviewed),
        ("Tender-specific questions", dashboard.generated_questions),
        ("Coverage (%)", dashboard.coverage_pct),
        ("Items requiring attention", dashboard.attention_items),
        ("Facts removed by Gate 3", dashboard.summary_sentences_removed),
    ]
    overview.column_dimensions["A"].width = 30
    overview.column_dimensions["B"].width = 60
    for row_index, (label, value) in enumerate(rows, start=1):
        overview.cell(row=row_index, column=1, value=label).font = Font(bold=True)
        overview.cell(row=row_index, column=2, value=value)

    answers_sheet = workbook.create_sheet("Answers")
    _header(answers_sheet, ANSWER_COLUMNS)
    for row_index, answer in enumerate(sorted(answers, key=lambda a: a.question_id), start=2):
        status = _answer_status(answer)
        values = _answer_row(answer)
        for column_index, value in enumerate(values, start=1):
            cell = answers_sheet.cell(row=row_index, column=column_index, value=value)
            cell.alignment = Alignment(vertical="top", wrap_text=column_index in (4, 6, 7, 10))
        answers_sheet.cell(row=row_index, column=5).fill = PatternFill(
            "solid", fgColor=STATUS_FILL[status].lstrip("#")
        )

    attention_sheet = workbook.create_sheet("Attention")
    _header(attention_sheet, [("Question ID", 14), ("Section", 40), ("Reason", 80)])
    for row_index, item in enumerate(model.attention, start=2):
        attention_sheet.cell(row=row_index, column=1, value=item.question_id)
        attention_sheet.cell(row=row_index, column=2, value=item.section)
        attention_sheet.cell(row=row_index, column=3, value=item.reason)

    summary_sheet = workbook.create_sheet("Section summaries")
    _header(summary_sheet, [("Section", 44), ("Summary sentence", 110), ("Sentences removed by Gate 3", 18)])
    row_index = 2
    for summary in summaries:
        if not summary.sentences:
            summary_sheet.cell(row=row_index, column=1, value=summary.section)
            summary_sheet.cell(row=row_index, column=3, value=summary.removed_sentences)
            row_index += 1
            continue
        for sentence in summary.sentences:
            summary_sheet.cell(row=row_index, column=1, value=summary.section)
            summary_sheet.cell(row=row_index, column=2, value=sentence)
            summary_sheet.cell(row=row_index, column=3, value=summary.removed_sentences)
            row_index += 1

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def build_analysis_json(
    model: ReportModel, answers: list[AnswerRecord], summaries: list[SectionSummary]
) -> bytes:
    document = {
        "tender": {
            "name": model.tender_name,
            "reference": model.control.tender_reference,
            "question_bank_version": model.control.question_bank_version,
            "source_documents": model.control.source_documents,
        },
        "report": {
            "version": model.control.report_version,
            "generated_at": model.generated_at.isoformat(),
            "approved_by": model.control.approved_by,
            "approved_at": model.control.approved_at.isoformat() if model.control.approved_at else None,
        },
        "dashboard": model.dashboard.model_dump(mode="json"),
        "answers": [
            {
                "question_id": a.question_id,
                "domain": a.domain,
                "section": a.section,
                "question": a.question,
                "status": STATUS_LABELS[_answer_status(a)],
                "value": a.value,
                "citations": [c.model_dump(mode="json") for c in a.citations],
                "question_source": a.source.value,
                "flagged": a.flagged,
                "flag_reason": a.flag_reason,
                "checks": [c.model_dump(mode="json") for c in a.checks],
                "reviewer_corrected": a.reviewer_corrected,
                "reviewed_by": a.reviewed_by,
                "reviewed_at": a.reviewed_at.isoformat() if a.reviewed_at else None,
                "excluded": a.excluded,
                "attempts": a.attempts,
            }
            for a in sorted(answers, key=lambda a: a.question_id)
        ],
        "section_summaries": [s.model_dump(mode="json") for s in summaries],
        "attention": [item.model_dump(mode="json") for item in model.attention],
    }
    return json.dumps(document, ensure_ascii=False, indent=2).encode("utf-8")
