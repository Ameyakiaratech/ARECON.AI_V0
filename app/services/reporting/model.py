"""Report view model. Built only from approved, non-excluded answers and their Gate 3 summaries."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.domain import AnswerRecord, AnswerStatus, SectionSummary, TenderDocument
from app.services.reporting.layout import clean_title
from app.services.reporting.theme import Status

NOT_FOUND_TEXT = "Not found in tender documents"
MAX_SOURCES_SHOWN = 2

METHODOLOGY = [
    "Every answer is taken from the uploaded tender documents only, and cites the document and page.",
    "Each answer passed automated checks (schema, citation, quote, values, conflicts) before review.",
    "Where the text could not be proven from the documents, the answer is shown as not found.",
    "Section summaries use only verified answers; every figure and name was fact-checked against them.",
    "Flagged answers were confirmed by a human reviewer before this report was approved.",
]


class ReportRow(BaseModel):
    question_id: str
    question: str
    answer: str
    source: str
    generated: bool
    status: Status
    flag_reason: str = ""


class ReportSection(BaseModel):
    number: int
    name: str
    domain: str = ""
    summary: list[str] = Field(default_factory=list)
    rows: list[ReportRow] = Field(default_factory=list)
    answered: int = 0
    not_found: int = 0
    reviewed: int = 0

    @property
    def title(self) -> str:
        """The section name without its question-bank number; the report numbers headings itself."""
        return clean_title(self.name)

    @property
    def total(self) -> int:
        return len(self.rows)

    @property
    def coverage_pct(self) -> float:
        return round(100 * self.answered / self.total, 1) if self.total else 0.0


class AttentionItem(BaseModel):
    question_id: str
    section: str
    reason: str


class Dashboard(BaseModel):
    total_questions: int
    answered: int
    not_found: int
    reviewed: int
    generated_questions: int
    sections: int
    coverage_pct: float
    attention_items: int
    summary_sentences_removed: int


class DocumentControl(BaseModel):
    report_version: int
    report_date: datetime
    tender_reference: str
    question_bank_version: int | None
    source_documents: list[str]
    approved_by: str
    approved_at: datetime | None


class ReportModel(BaseModel):
    title: str
    subtitle: str
    tender_name: str
    tender_id: str
    classification: str
    organisation: str
    generated_at: datetime
    dashboard: Dashboard
    control: DocumentControl
    sections: list[ReportSection]
    attention: list[AttentionItem] = Field(default_factory=list)
    methodology: list[str] = Field(default_factory=lambda: list(METHODOLOGY))


def _source_text(answer: AnswerRecord) -> str:
    if not answer.citations:
        return "-"
    shown = [f"{c.document_name}, p. {c.page}" for c in answer.citations[:MAX_SOURCES_SHOWN]]
    extra = len(answer.citations) - MAX_SOURCES_SHOWN
    if extra > 0:
        shown.append(f"+{extra} more")
    return "; ".join(shown)


def _status(answer: AnswerRecord) -> Status:
    if answer.status == AnswerStatus.NOT_FOUND:
        return Status.NOT_FOUND
    if answer.reviewer_corrected or (answer.flagged and answer.reviewed_at is not None):
        return Status.REVIEWED
    return Status.VERIFIED


def build_report_model(
    *,
    tender: TenderDocument,
    answers: list[AnswerRecord],
    summaries: list[SectionSummary],
    generated_at: datetime,
    report_version: int = 1,
    organisation: str = "Kiaratech Solutions",
    classification: str = "Strictly Confidential",
) -> ReportModel:
    included = sorted((a for a in answers if not a.excluded), key=lambda a: a.question_id)
    summary_by_section = {s.section: s for s in summaries}

    sections: dict[str, ReportSection] = {}
    for answer in included:
        if answer.section not in sections:
            sections[answer.section] = ReportSection(
                number=len(sections) + 1, name=answer.section, domain=answer.domain
            )
        section = sections[answer.section]
        status = _status(answer)
        verified = status != Status.NOT_FOUND and answer.value is not None
        section.rows.append(
            ReportRow(
                question_id=answer.question_id,
                question=answer.question,
                answer=answer.value if verified and answer.value else NOT_FOUND_TEXT,
                source=_source_text(answer) if verified else "-",
                generated=answer.source.value == "generated",
                status=status,
                flag_reason=answer.flag_reason if answer.flagged else "",
            )
        )
        if status == Status.NOT_FOUND:
            section.not_found += 1
        else:
            section.answered += 1
            if status == Status.REVIEWED:
                section.reviewed += 1

    for section in sections.values():
        summary = summary_by_section.get(section.name)
        section.summary = summary.sentences if summary else []

    ordered = list(sections.values())
    total = len(included)
    answered = sum(s.answered for s in ordered)
    attention = [
        AttentionItem(question_id=r.question_id, section=s.name, reason=r.flag_reason or "Flagged for review")
        for s in ordered
        for r in s.rows
        if r.status in (Status.NOT_FOUND, Status.REVIEWED)
    ]
    dashboard = Dashboard(
        total_questions=total,
        answered=answered,
        not_found=total - answered,
        reviewed=sum(s.reviewed for s in ordered),
        generated_questions=sum(1 for a in included if a.source.value == "generated"),
        sections=len(ordered),
        coverage_pct=round(100 * answered / total, 1) if total else 0.0,
        attention_items=len(attention),
        summary_sentences_removed=sum(s.removed_sentences for s in summaries),
    )
    control = DocumentControl(
        report_version=report_version,
        report_date=generated_at,
        tender_reference=tender.id,
        question_bank_version=tender.question_bank_version,
        source_documents=[f.name for f in tender.files],
        approved_by=tender.approved_by or "-",
        approved_at=tender.approved_at,
    )
    return ReportModel(
        title="Tender Analysis Report",
        subtitle="Executive analysis of tender documents",
        tender_name=tender.name,
        tender_id=tender.id,
        classification=classification,
        organisation=organisation,
        generated_at=generated_at,
        dashboard=dashboard,
        control=control,
        sections=ordered,
        attention=attention,
    )
