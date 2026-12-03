"""Snapshot view model: the single structure used by the PDF and the JSON export.

Values come only from verified answers and rule-based indicators. Missing facts are labelled
'Not stated in documents'; nothing is estimated.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.pretender import AnswerStatus, PreAnswer, PreQuestion
from app.services.pretender.composer import ComposedContent
from app.services.pretender.normalise import format_inr

NOT_STATED = "Not stated in documents"
DISCLAIMER = (
    "Decision support only. This snapshot states facts found in the uploaded documents. "
    "The decision to participate stays with you."
)

FIGURE_IDS = [
    ("Estimated project cost", "PT-B01"),
    ("Tender document fee", "PT-B03"),
    ("EMD / bid security", "PT-B04"),
    ("Completion period", "PT-D08"),
    ("Bid submission due", "PT-D05"),
    ("Built-up area", "PT-C04"),
]
TIMELINE_IDS = [
    ("Published", "PT-D01"),
    ("Pre-bid meeting", "PT-D03"),
    ("Last pre-bid query", "PT-D04"),
    ("Bid submission", "PT-D05"),
    ("Technical opening", "PT-D06"),
    ("Financial opening", "PT-D07"),
]
SHORT_LABELS: dict[str, str] = {
    "PT-A05": "Contract type",
    "PT-A06": "Bid submission portal or mode",
    "PT-A07": "Corrigendum or addendum",
    "PT-B02": "Estimated cost incl. or excl. GST",
    "PT-B05": "EMD exemption",
    "PT-B06": "Performance security",
    "PT-B07": "Mobilisation advance",
    "PT-B08": "Price variation or escalation",
    "PT-B09": "Payment terms",
    "PT-B10": "Liquidated damages (rate and cap)",
    "PT-C01": "Project type",
    "PT-C02": "Location",
    "PT-C04": "Total built-up area",
    "PT-C05": "Buildings or blocks and floors",
    "PT-C06": "Scope of work (summary)",
    "PT-C07": "Major work components",
    "PT-E01": "Minimum average annual turnover",
    "PT-E02": "Similar-work experience",
    "PT-E03": "Minimum net worth",
    "PT-E04": "Contractor registration or class",
    "PT-E05": "Joint venture or consortium",
    "PT-E06": "Key personnel",
    "PT-E07": "Key plant and machinery",
    "PT-E08": "Other mandatory registrations",
    "PT-G01": "Inviting officer and contact",
    "PT-G02": "Envelopes and documents to submit",
}
OVERVIEW_IDS = ["PT-C01", "PT-C02", "PT-C04", "PT-C05", "PT-A05", "PT-C06", "PT-C07"]
COMMERCIAL_IDS = ["PT-B02", "PT-B05", "PT-B06", "PT-B07", "PT-B08", "PT-B09", "PT-B10"]
ELIGIBILITY_IDS = ["PT-E01", "PT-E02", "PT-E03", "PT-E04", "PT-E05", "PT-E06", "PT-E07", "PT-E08"]
SUBMISSION_IDS = ["PT-A06", "PT-A07", "PT-G01", "PT-G02"]


class Entry(BaseModel):
    question_id: str
    label: str
    value: str
    source: str
    status: AnswerStatus
    date: str | None = None  # ISO date, for the timeline


class Indicator(BaseModel):
    label: str
    value: str
    urgent: bool = False


class SnapshotView(BaseModel):
    project_name: str
    tender_reference: str
    issuing_authority: str
    report_date: datetime
    bank_version: int
    model: str
    composed_by: str
    headline: str
    summary: str
    figures: list[Entry]
    timeline: list[Entry]
    overview: list[Entry]
    commercial: list[Entry]
    eligibility: list[Entry]
    submission: list[Entry]
    indicators: list[Indicator]
    flags: list[dict[str, Any]] = Field(default_factory=list)
    sections: list[dict[str, str]] = Field(default_factory=list)
    sources: list[Entry]
    completeness_found: int
    completeness_total: int
    disclaimer: str = DISCLAIMER


def _source(answer: PreAnswer | None) -> str:
    if answer is None or not answer.citations:
        return "-"
    first = answer.citations[0]
    extra = len(answer.citations) - 1
    text = f"{first.document}, p. {first.page}"
    return f"{text} (+{extra} more)" if extra > 0 else text


def _display(answer: PreAnswer | None) -> str:
    if answer is None or answer.status == AnswerStatus.NOT_STATED or not answer.value:
        return NOT_STATED
    text = answer.value
    if answer.status == AnswerStatus.CONFLICTING:
        return f"{text} (documents disagree)"
    money = answer.normalised if answer.normalised and answer.normalised.get("kind") == "money" else None
    if money and money.get("amount_inr") is not None:
        text = f"{text}  ({format_inr(money['amount_inr'])})"
    if answer.changed_from:
        text = f"{text}  (changed by corrigendum from: {answer.changed_from})"
    return text


def _entry(question: PreQuestion, answer: PreAnswer | None, label: str | None = None) -> Entry:
    status = answer.status if answer else AnswerStatus.NOT_STATED
    date = None
    if answer and answer.normalised and answer.normalised.get("kind") == "date":
        date = answer.normalised.get("date")
    return Entry(
        question_id=question.id,
        label=label or SHORT_LABELS.get(question.id) or question.question.rstrip("?"),
        value=_display(answer),
        source=_source(answer),
        status=status,
        date=date,
    )


def _indicator_list(indicators: dict[str, Any]) -> list[Indicator]:
    rows: list[Indicator] = []
    deadline = indicators.get("days_to_bid_deadline")
    if deadline:
        days = deadline["days"]
        text = "Deadline has passed" if days < 0 else f"{days} days left"
        rows.append(Indicator(label="Bid deadline", value=text, urgent=bool(deadline.get("urgent"))))
    if "emd_percent_of_cost" in indicators:
        rows.append(
            Indicator(label="EMD as % of cost", value=f"{indicators['emd_percent_of_cost']['percent']:.2f}%")
        )
    if "cost_per_sqm_inr" in indicators:
        rows.append(
            Indicator(
                label="Cost per sq m",
                value=f"{format_inr(indicators['cost_per_sqm_inr']['amount_inr'])} per sq m",
            )
        )
    if "completion_months" in indicators:
        rows.append(
            Indicator(label="Completion", value=f"{indicators['completion_months']['months']} months")
        )
    return rows


def build_snapshot(
    *,
    project_name: str,
    report_date: datetime,
    bank_version: int,
    model: str,
    composed_by: str,
    content: ComposedContent,
    questions: dict[str, PreQuestion],
    answers: dict[str, PreAnswer],
    indicators: dict[str, Any],
) -> SnapshotView:
    def entries(ids: list[str]) -> list[Entry]:
        return [_entry(questions[qid], answers.get(qid)) for qid in ids]

    figures = [_entry(questions[qid], answers.get(qid), label) for label, qid in FIGURE_IDS]
    timeline = [_entry(questions[qid], answers.get(qid), label) for label, qid in TIMELINE_IDS]
    timeline.sort(key=lambda e: (e.date is None, e.date or ""))
    sources = [_entry(question, answers.get(question.id)) for question in questions.values()]
    found = sum(1 for a in answers.values() if a.status == AnswerStatus.FOUND)

    return SnapshotView(
        project_name=project_name,
        tender_reference=_display(answers.get("PT-A02")),
        issuing_authority=_display(answers.get("PT-A03")),
        report_date=report_date,
        bank_version=bank_version,
        model=model,
        composed_by=composed_by,
        headline=content.headline,
        summary=content.summary,
        figures=figures,
        timeline=timeline,
        overview=entries(OVERVIEW_IDS),
        commercial=entries(COMMERCIAL_IDS),
        eligibility=entries(ELIGIBILITY_IDS),
        submission=entries(SUBMISSION_IDS),
        indicators=_indicator_list(indicators),
        flags=[flag.model_dump(mode="json") for flag in content.flags],
        sections=[s.model_dump() for s in content.sections],
        sources=sources,
        completeness_found=found,
        completeness_total=len(questions),
    )
