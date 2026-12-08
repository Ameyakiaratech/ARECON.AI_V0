"""Grounded answering for one question (PDF sections 4.2 and 7).

Flow: retrieve top-k chunks of this tender -> minimise & redact -> prompt guard -> LLM gateway ->
schema check -> restore redactions -> citation/quote/value/conflict checks -> one retry -> else
'not found' (flagged for the reviewer). Only the application writes the verified answer.
"""

import logging

from pydantic import ValidationError

from app.core.config import Settings
from app.models.domain import (
    AnswerRecord,
    AnswerStatus,
    CheckOutcome,
    Citation,
    DocumentKind,
    QuestionSpec,
)
from app.schemas.llm import Answer
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.ai.prompts import SYSTEM_ANSWER, answer_user_prompt
from app.services.audit import AuditService
from app.services.grounding.validator import EvidencePool, GroundingResult, validate_answer
from app.services.security.broker import TenderIndex
from app.services.security.excerpts import build_excerpts
from app.services.security.redactor import Redactor, restore

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 2  # one automatic retry, as specified


class GroundedAnswerer:
    def __init__(self, *, gateway: LLMGateway, settings: Settings, audit: AuditService) -> None:
        self._gateway = gateway
        self._settings = settings
        self._audit = audit

    async def answer(
        self,
        *,
        tender_id: str,
        spec: QuestionSpec,
        query_vector: list[float],
        index: TenderIndex,
        budget: CallBudget,
        actor: str,
    ) -> AnswerRecord:
        scored = index.search(query_vector, self._settings.retrieval_top_k)
        corrigenda = frozenset(
            item.chunk.chunk_id
            for item in scored
            if item.chunk.document_kind == DocumentKind.CORRIGENDUM
            and item.score >= self._settings.answerability_min_score
        )
        pool = EvidencePool(
            chunks={item.chunk.chunk_id: item.chunk for item in scored},
            corrigendum_ids=corrigenda,
        )

        feedback: str | None = None
        last_checks: tuple[CheckOutcome, ...] = ()
        attempts = 0
        for attempt in range(1, MAX_ATTEMPTS + 1):
            attempts = attempt
            mapping: dict[str, str] = {}
            redactor = Redactor(self._settings.mask_client_names)
            excerpts = build_excerpts(
                scored,
                max_chars=self._settings.max_excerpt_chars,
                redactor=redactor,
                mapping=mapping,
            )
            user_prompt = answer_user_prompt(spec, [e.render() for e in excerpts], feedback)
            result = await self._gateway.complete_json(
                system=SYSTEM_ANSWER,
                user=user_prompt,
                budget=budget,
                purpose=f"answer:{spec.question_id}",
            )
            await self._audit.record(
                "llm.answer_attempt",
                actor=actor,
                tender_id=tender_id,
                payload={
                    "question_id": spec.question_id,
                    "attempt": attempt,
                    "excerpt_chunk_ids": [str(e.chunk.chunk_id) for e in excerpts],
                    "prompt": user_prompt,
                    "response": result.raw,
                    "prompt_tokens": result.prompt_tokens,
                    "completion_tokens": result.completion_tokens,
                },
            )

            answer = self._parse(result.payload, spec.question_id)
            if answer is None:
                feedback = "schema: output is not a valid answer contract"
                last_checks = (CheckOutcome(name="schema", passed=False, reason=feedback),)
                continue

            restored = self._restore(answer, mapping)
            grounding = validate_answer(restored, spec, pool, self._settings.quote_match_threshold)
            last_checks = grounding.checks
            if grounding.passed:
                return self._to_record(tender_id, spec, restored, pool, grounding, attempts)
            feedback = grounding.failure_summary()
            logger.info(
                "answer failed grounding; retrying",
                extra={"question_id": spec.question_id, "attempt": attempt},
            )

        return AnswerRecord(
            tender_id=tender_id,
            question_id=spec.question_id,
            question=spec.question,
            domain=spec.domain,
            section=spec.section,
            answer_type=spec.answer_type,
            source=spec.source,
            status=AnswerStatus.NOT_FOUND,
            checks=list(last_checks),
            attempts=attempts,
            flagged=True,
            flag_reason=f"Not found after validation retry: {feedback or 'unknown'}",
        )

    @staticmethod
    def _parse(payload: object, question_id: str) -> Answer | None:
        if payload is None:
            return None
        try:
            answer = Answer.model_validate(payload)
        except ValidationError:
            return None
        if answer.question_id != question_id:
            return None
        return answer

    @staticmethod
    def _restore(answer: Answer, mapping: dict[str, str]) -> Answer:
        if not mapping:
            return answer
        return answer.model_copy(
            update={
                "value": restore(answer.value, mapping) if answer.value is not None else None,
                "citations": [
                    c.model_copy(update={"quote": restore(c.quote, mapping)}) for c in answer.citations
                ],
            }
        )

    @staticmethod
    def _to_record(
        tender_id: str,
        spec: QuestionSpec,
        answer: Answer,
        pool: EvidencePool,
        grounding: GroundingResult,
        attempts: int,
    ) -> AnswerRecord:
        if answer.status == "not_found":
            status = AnswerStatus.NOT_FOUND
            value = None
            citations: list[Citation] = []
        else:
            status = AnswerStatus.VERIFIED
            value = answer.value
            citations = [
                Citation(
                    chunk_id=c.chunk_id,
                    page=c.page,
                    quote=c.quote,
                    document_name=pool.chunks[c.chunk_id].document_name,
                )
                for c in answer.citations
            ]
        return AnswerRecord(
            tender_id=tender_id,
            question_id=spec.question_id,
            question=spec.question,
            domain=spec.domain,
            section=spec.section,
            answer_type=spec.answer_type,
            source=spec.source,
            status=status,
            value=value,
            citations=citations,
            checks=list(grounding.checks),
            attempts=attempts,
            flagged=grounding.flagged,
            flag_reason=grounding.flag_reason,
        )
