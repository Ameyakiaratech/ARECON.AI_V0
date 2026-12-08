"""Pure, deterministic grounding rules (PDF section 7.2). No I/O, no LLM calls."""

import re

from rapidfuzz import fuzz

from app.models.domain import AnswerType

NUMBER_RE = re.compile(r"\d+(?:[.,/\-]\d+)*")
WHITESPACE_RE = re.compile(r"\s+")
MONTH_RE = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b")
NUMERIC_DATE_RE = re.compile(r"\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}|\d{4}-\d{2}-\d{2}")
DURATION_UNIT_RE = re.compile(r"\b(day|days|week|weeks|month|months|year|years|hour|hours)\b")
YES_NO_RE = re.compile(r"^(yes|no)\b", re.IGNORECASE)


def normalise(text: str) -> str:
    return WHITESPACE_RE.sub(" ", text).strip().lower()


def numeric_tokens(text: str) -> set[str]:
    """Numbers in a string with thousands separators removed, e.g. '1,50,000' -> '150000'."""
    return {match.replace(",", "") for match in NUMBER_RE.findall(text)}


def quote_matches(quote: str, chunk_text: str, threshold: int) -> bool:
    """Check 3: quote is in the cited chunk, exactly or with a fuzzy match >= threshold."""
    q, c = normalise(quote), normalise(chunk_text)
    if not q:
        return False
    return q in c or fuzz.partial_ratio(q, c) >= threshold


def values_match(value: str, quotes: list[str]) -> bool:
    """Check 4: every number in the value appears (as a whole token) in the quoted evidence."""
    value_tokens = numeric_tokens(value)
    evidence_tokens: set[str] = set()
    for quote in quotes:
        evidence_tokens |= numeric_tokens(quote)
    return value_tokens <= evidence_tokens


def value_matches_type(value: str, answer_type: AnswerType) -> bool:
    """Check 1: the value has the shape expected for the question's answer type."""
    text = value.strip()
    if not text:
        return False
    lowered = text.lower()
    has_digit = any(ch.isdigit() for ch in text)
    match answer_type:
        case AnswerType.NUMBER | AnswerType.MONEY:
            return has_digit
        case AnswerType.PERCENTAGE:
            return has_digit and ("%" in text or "percent" in lowered)
        case AnswerType.DATE:
            return bool(NUMERIC_DATE_RE.search(text)) or (has_digit and bool(MONTH_RE.search(lowered)))
        case AnswerType.DURATION:
            return has_digit and bool(DURATION_UNIT_RE.search(lowered))
        case AnswerType.YES_NO:
            return bool(YES_NO_RE.match(text))
        case AnswerType.TEXT:
            return True
    return False
