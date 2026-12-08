"""Rule-based normalisation and derived indicators. Pure Python: the LLM never computes these values.

Every parser returns None when it cannot read the text. A value that cannot be normalised is still
shown exactly as written in the document; it is never guessed.
"""

import re
from datetime import UTC, date, datetime
from typing import Any

from app.models.pretender import AnswerStatus, PreAnswer

SQFT_TO_SQM = 0.09290304
LAKH = 100_000
CRORE = 10_000_000

_AMOUNT_RE = re.compile(
    r"(?P<amount>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>crores?|cr\.?|lakhs?|lacs?|lakh|l\b)?",
    re.IGNORECASE,
)
_DATE_NUMERIC_RE = re.compile(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b")
_DATE_TEXT_RE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,?\s+(\d{4})\b",
    re.IGNORECASE,
)
_TIME_RE = re.compile(r"\b(\d{1,2})[:.](\d{2})\s*(hrs?|hours?|am|pm)?\b", re.IGNORECASE)
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|per\s*cent|percent)", re.IGNORECASE)
_DURATION_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(days?|months?|years?|yrs?)\b", re.IGNORECASE)
_AREA_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(sq\.?\s*m(?:tr|trs|etres?|eters?)?|sqm|sq\.?\s*mt|square\s*met(?:er|re)s?"
    r"|sq\.?\s*ft|sft|sq\.?\s*feet|square\s*feet)",
    re.IGNORECASE,
)
_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}  # fmt: skip
_NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def primary_kind(answer_type: str) -> str:
    """'Money + duration' -> 'money'; 'Date-time' -> 'date'; anything else is returned lower-cased."""
    head = re.split(r"\s*\+|\(", answer_type, maxsplit=1)[0].strip().lower()
    if head.startswith("date"):
        return "date"
    return head


def parse_money(text: str) -> float | None:
    """Rupee amount from text such as 'Rs. 5,00,000/-', '2.5 Cr', '250 lakh' or '₹ 1.2 crore'."""
    for match in _AMOUNT_RE.finditer(text):
        raw = match.group("amount").replace(",", "")
        try:
            amount = float(raw)
        except ValueError:
            continue
        unit = (match.group("unit") or "").lower()
        if unit.startswith("cr"):
            amount *= CRORE
        elif unit.startswith(("lak", "lac", "l")) and unit:
            amount *= LAKH
        return amount
    return None


def parse_date(text: str) -> tuple[date, str | None] | None:
    """Date and optional time of day from text. Day-first, as used in Indian tender notices."""
    match = _DATE_TEXT_RE.search(text)
    if match:
        day, month, year = int(match.group(1)), _MONTHS[match.group(2).lower()[:3]], match.group(3)
    else:
        numeric = _DATE_NUMERIC_RE.search(text)
        if not numeric:
            return None
        day, month, year = int(numeric.group(1)), int(numeric.group(2)), numeric.group(3)
    try:
        value = date(int(year), int(month), int(day))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    time_match = _TIME_RE.search(text)
    clock = f"{int(time_match.group(1)):02d}:{time_match.group(2)}" if time_match else None
    return value, clock


def parse_percentage(text: str) -> float | None:
    match = _PERCENT_RE.search(text)
    return float(match.group(1)) if match else None


def parse_duration_days(text: str) -> float | None:
    match = _DURATION_RE.search(text)
    if not match:
        return None
    amount = float(match.group(1))
    unit = match.group(2).lower()
    if unit.startswith("day"):
        return amount
    if unit.startswith("month"):
        return amount * 30.4
    return amount * 365.0  # years


def parse_area_sqm(text: str) -> float | None:
    match = _AREA_RE.search(text)
    if not match:
        return None
    amount = float(match.group(1).replace(",", ""))
    return amount * SQFT_TO_SQM if "f" in match.group(2).lower() else amount


def normalise(answer_type: str, value: str | None) -> dict[str, Any] | None:
    """Normalised form of a value for its answer type, or None when the value cannot be read exactly."""
    if not value:
        return None
    kind = primary_kind(answer_type)
    if kind == "money":
        amount = parse_money(value)
        return {"kind": "money", "amount_inr": amount} if amount is not None else None
    if kind == "date":
        parsed = parse_date(value)
        if parsed is None:
            return None
        day, clock = parsed
        return {"kind": "date", "date": day.isoformat(), "time": clock}
    if kind == "percentage":
        percent = parse_percentage(value)
        return {"kind": "percentage", "percent": percent} if percent is not None else None
    if kind == "duration":
        days = parse_duration_days(value)
        return {"kind": "duration", "days": days, "months": days / 30.4} if days is not None else None
    if kind == "area":
        sqm = parse_area_sqm(value)
        return {"kind": "area", "sqm": sqm} if sqm is not None else None
    if kind == "number":
        number = _NUMBER_RE.search(value)
        return {"kind": "number", "value": float(number.group(0).replace(",", ""))} if number else None
    return None


def format_is_valid(answer_type: str, value: str | None) -> bool:
    """Format check (fact-check 'Format'): the value must match the question's answer type."""
    if not value or not value.strip():
        return False
    kind = primary_kind(answer_type)
    if kind in {"money", "date", "percentage", "duration", "area", "number"}:
        return normalise(answer_type, value) is not None
    # yes/no, text, category, list: the value is the document's own sentence (any non-empty wording)
    return True


def format_inr(amount: float) -> str:
    """Indian-style rupee text: ₹ 2.50 Cr, ₹ 25.00 L, or the full amount for small values."""
    if amount >= CRORE:
        return f"₹ {amount / CRORE:,.2f} Cr"
    if amount >= LAKH:
        return f"₹ {amount / LAKH:,.2f} L"
    return f"₹ {amount:,.0f}"


def _value_of(answers: dict[str, PreAnswer], question_id: str, kind: str) -> dict[str, Any] | None:
    answer = answers.get(question_id)
    if answer is None or answer.status != AnswerStatus.FOUND or not answer.normalised:
        return None
    return answer.normalised if answer.normalised.get("kind") == kind else None


def derive_indicators(
    answers: dict[str, PreAnswer], *, report_date: datetime, urgent_days: int
) -> dict[str, Any]:
    """Indicators calculated by rule from verified answers. Each one names the questions it uses."""
    indicators: dict[str, Any] = {}

    deadline = _value_of(answers, "PT-D05", "date")
    if deadline is not None:
        days = (date.fromisoformat(deadline["date"]) - report_date.astimezone(UTC).date()).days
        indicators["days_to_bid_deadline"] = {
            "days": days,
            "urgent": 0 <= days <= urgent_days,
            "basis": ["PT-D05"],
        }

    cost = _value_of(answers, "PT-B01", "money")
    emd = _value_of(answers, "PT-B04", "money")
    if cost and emd and cost["amount_inr"]:
        indicators["emd_percent_of_cost"] = {
            "percent": round(100 * emd["amount_inr"] / cost["amount_inr"], 2),
            "basis": ["PT-B01", "PT-B04"],
        }

    area = _value_of(answers, "PT-C04", "area")
    if cost and area and area["sqm"]:
        indicators["cost_per_sqm_inr"] = {
            "amount_inr": round(cost["amount_inr"] / area["sqm"], 2),
            "basis": ["PT-B01", "PT-C04"],
        }

    completion = _value_of(answers, "PT-D08", "duration")
    if completion and completion["months"]:
        indicators["completion_months"] = {"months": round(completion["months"], 1), "basis": ["PT-D08"]}

    found = sum(1 for a in answers.values() if a.status == AnswerStatus.FOUND)
    indicators["completeness"] = {"found": found, "total": len(answers), "basis": ["all"]}
    return indicators
