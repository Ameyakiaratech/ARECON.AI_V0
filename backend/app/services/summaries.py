"""Section summaries written only from verified answers, plus the Gate 3 fact-check."""

from pydantic import ValidationError

from app.core.config import Settings
from app.models.domain import AnswerRecord, AnswerStatus, SectionSummary
from app.schemas.llm import SummaryOutput
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.ai.prompts import SYSTEM_SUMMARY, summary_user_prompt
from app.services.grounding.summary_check import split_supported

MAX_ATTEMPTS = 2


def _evidence_lines(answers: list[AnswerRecord]) -> list[str]:
    lines = []
    for answer in answers:
        quotes = " / ".join(c.quote for c in answer.citations)
        lines.append(f"- {answer.question_id} | {answer.question} => {answer.value} | quotes: {quotes}")
    return lines


def _evidence_text(answers: list[AnswerRecord]) -> str:
    parts: list[str] = []
    for answer in answers:
        parts.append(answer.value or "")
        parts.extend(c.quote for c in answer.citations)
    return "\n".join(parts)


def verified_for_section(answers: list[AnswerRecord]) -> list[AnswerRecord]:
    return [a for a in answers if a.status == AnswerStatus.VERIFIED and not a.excluded]


class SectionSummariser:
    def __init__(self, *, gateway: LLMGateway, settings: Settings) -> None:
        self._gateway = gateway
        self._settings = settings

    async def summarise(
        self, *, tender_id: str, section: str, answers: list[AnswerRecord], budget: CallBudget
    ) -> SectionSummary:
        verified = verified_for_section(answers)
        if not verified:
            return SectionSummary(tender_id=tender_id, section=section)

        evidence = _evidence_text(verified)
        feedback: str | None = None
        supported: list[str] = []
        removed = 0
        for _attempt in range(MAX_ATTEMPTS):
            result = await self._gateway.complete_json(
                system=SYSTEM_SUMMARY,
                user=summary_user_prompt(section, _evidence_lines(verified), feedback),
                budget=budget,
                purpose=f"summary:{section}",
            )
            try:
                sentences = SummaryOutput.model_validate(result.payload or {}).sentences
            except ValidationError:
                sentences = []
            supported, unsupported = split_supported(sentences, evidence)
            removed = len(unsupported)
            if not unsupported:
                break
            feedback = "; ".join(unsupported)[:500]
        return SectionSummary(
            tender_id=tender_id,
            section=section,
            sentences=supported,
            removed_sentences=removed,
        )

    @staticmethod
    def revalidate(summary: SectionSummary, answers: list[AnswerRecord]) -> SectionSummary:
        """Deterministic Gate 3 re-run at approval time, so reviewer corrections cannot leave stale facts."""
        evidence = _evidence_text(verified_for_section(answers))
        supported, unsupported = split_supported(summary.sentences, evidence)
        return summary.model_copy(
            update={
                "sentences": supported,
                "removed_sentences": summary.removed_sentences + len(unsupported),
            }
        )
