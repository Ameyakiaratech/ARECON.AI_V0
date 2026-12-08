"""Verification of extracted values against the parsed document text.

Extraction takes each value verbatim from a passage, so verification is strict: the value must be an
exact substring of the cited sentence, and that sentence must be an exact substring of the cited page.
Nothing is compared fuzzily and no model output is trusted.
"""

import re
from dataclasses import dataclass, field

from app.models.pretender import AnswerStatus, CheckResult, PreCitation, PreQuestion
from app.services.pretender.normalise import format_is_valid

_NUMBER_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?")
_SPACE_RE = re.compile(r"\s+")


def normalise_ws(text: str) -> str:
    """Collapses runs of whitespace. Page text and extracted values use this same form."""
    return _SPACE_RE.sub(" ", text).strip()


class PageIndex:
    """Normalised page text per document, used to verify that every value is quoted exactly."""

    def __init__(self, pages: dict[str, dict[int, str]]) -> None:
        self._pages = pages

    @property
    def documents(self) -> set[str]:
        return set(self._pages)

    def text(self, document: str, page: int) -> str | None:
        return self._pages.get(document, {}).get(page)


@dataclass
class CheckedAnswer:
    question_id: str
    status: AnswerStatus
    value: str | None = None
    citations: list[PreCitation] = field(default_factory=list)
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)


def numeric_tokens(text: str) -> list[str]:
    return _NUMBER_TOKEN_RE.findall(text.replace(",", ""))


def verify_candidate(
    question: PreQuestion,
    *,
    value: str,
    quote: str,
    document: str,
    page: int,
    pages: PageIndex,
    scanned: bool = False,
) -> CheckedAnswer:
    """Accepts a candidate only when value, quote and page agree exactly; otherwise not stated."""
    value = normalise_ws(value)
    quote = normalise_ws(quote)
    page_text = pages.text(document, page)
    checks: list[CheckResult] = []

    if page_text is None:
        checks.append(CheckResult(name="citation", passed=False, reason=f"{document} has no page {page}"))
    elif quote not in page_text:
        checks.append(CheckResult(name="quote", passed=False, reason="quote is not on the cited page"))
    elif value not in quote:
        checks.append(
            CheckResult(name="verbatim", passed=False, reason="value is not in the quoted sentence")
        )
    else:
        checks.append(CheckResult(name="citation", passed=True))
        checks.append(CheckResult(name="verbatim", passed=True))

    if all(check.passed for check in checks):
        if not format_is_valid(question.answer_type, value):
            checks.append(
                CheckResult(
                    name="format", passed=False, reason=f"value does not match {question.answer_type}"
                )
            )
        else:
            checks.append(CheckResult(name="format", passed=True))

    if scanned and all(check.passed for check in checks):
        # OCR can misread digits, so an answer from a scan is marked for confirmation against the scan.
        checks.append(
            CheckResult(name="ocr", passed=True, reason="read from a scanned page; confirm against the scan")
        )

    if all(check.passed for check in checks):
        return CheckedAnswer(
            question.id,
            AnswerStatus.FOUND,
            value=value,
            citations=[PreCitation(document=document, page=page, quote=quote)],
            checks=checks,
        )
    return CheckedAnswer(question.id, AnswerStatus.NOT_STATED, checks=checks)
