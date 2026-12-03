"""Evaluation harness (PDF section 8 / roadmap phase 5): field-level accuracy against gold answers."""

from dataclasses import dataclass, field

from app.models.domain import AnswerRecord, AnswerStatus
from app.services.grounding.rules import normalise, numeric_tokens


@dataclass(frozen=True)
class GoldAnswer:
    question_id: str
    expected: str


@dataclass
class EvaluationReport:
    total: int = 0
    correct: int = 0
    not_found: int = 0
    missing: int = 0
    mismatches: list[dict[str, str]] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0

    @property
    def not_found_rate(self) -> float:
        return self.not_found / self.total if self.total else 0.0


def matches_expected(expected: str, actual: str) -> bool:
    """Numbers must match as whole tokens; text must contain the expected phrase (case-insensitive)."""
    expected_norm, actual_norm = normalise(expected), normalise(actual)
    if not expected_norm:
        return not actual_norm
    expected_numbers = numeric_tokens(expected)
    if expected_numbers:
        return expected_numbers <= numeric_tokens(actual)
    return expected_norm in actual_norm


def evaluate(answers: list[AnswerRecord], gold: list[GoldAnswer]) -> EvaluationReport:
    by_id = {a.question_id: a for a in answers}
    report = EvaluationReport(total=len(gold))
    for item in gold:
        answer = by_id.get(item.question_id)
        if answer is None:
            report.missing += 1
            report.mismatches.append({"question_id": item.question_id, "reason": "no answer produced"})
            continue
        if answer.status == AnswerStatus.NOT_FOUND:
            report.not_found += 1
            report.mismatches.append({"question_id": item.question_id, "reason": "not found"})
            continue
        if matches_expected(item.expected, answer.value or ""):
            report.correct += 1
        else:
            report.mismatches.append(
                {
                    "question_id": item.question_id,
                    "reason": f"expected '{item.expected}', got '{answer.value}'",
                }
            )
    return report
