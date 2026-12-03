"""Gate 4 - human review: corrections are re-validated against the source, and approval locks the answers."""

from datetime import UTC, datetime

from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.db.repositories import AnswerRepository, SummaryRepository, TenderRepository
from app.models.domain import (
    AnswerRecord,
    AnswerStatus,
    Citation,
    QuestionSpec,
    SectionSummary,
    TenderDocument,
    TenderStatus,
)
from app.schemas.llm import Answer
from app.schemas.review import AnswerCorrection
from app.services.audit import AuditService
from app.services.grounding.validator import EvidencePool, validate_answer
from app.services.security.broker import ReadOnlyTenderBroker
from app.services.summaries import SectionSummariser, verified_for_section
from app.services.tenders import require_tender


class ReviewService:
    def __init__(
        self,
        *,
        tenders: TenderRepository,
        answers: AnswerRepository,
        summaries: SummaryRepository,
        broker: ReadOnlyTenderBroker,
        settings: Settings,
        audit: AuditService,
    ) -> None:
        self._tenders = tenders
        self._answers = answers
        self._summaries = summaries
        self._broker = broker
        self._settings = settings
        self._audit = audit

    async def list_answers(self, tender_id: str) -> list[AnswerRecord]:
        await require_tender(self._tenders, tender_id)
        return await self._answers.list_for_tender(tender_id)

    async def list_summaries(self, tender_id: str) -> list[SectionSummary]:
        await require_tender(self._tenders, tender_id)
        return await self._summaries.list_for_tender(tender_id)

    async def review_answer(
        self, tender_id: str, question_id: str, body: AnswerCorrection, *, reviewer: str
    ) -> AnswerRecord:
        tender = await require_tender(self._tenders, tender_id)
        self._require_review_stage(tender)
        record = await self._answers.get(tender_id, question_id)
        if record is None:
            raise NotFoundError("answer not found")

        action = "confirm"
        if body.excluded is not None:
            record.excluded = body.excluded
            action = "exclude" if body.excluded else "include"
        if body.value is not None or body.citations:
            record = await self._apply_correction(tender_id, record, body, reviewer)
            action = "correct"
        if body.confirmed or action == "correct":
            record.reviewed_by = reviewer
            record.reviewed_at = datetime.now(UTC)

        await self._answers.upsert(record)
        await self._audit.record(
            "review.answer",
            actor=reviewer,
            tender_id=tender_id,
            payload={"question_id": question_id, "action": action, "status": record.status.value},
        )
        return record

    async def _apply_correction(
        self, tender_id: str, record: AnswerRecord, body: AnswerCorrection, reviewer: str
    ) -> AnswerRecord:
        if not body.value or not body.citations:
            raise ValidationFailedError("a correction needs both a value and at least one citation")
        chunks = await self._broker.fetch_chunks(tender_id, [c.chunk_id for c in body.citations])
        pool = EvidencePool(chunks=chunks)
        try:
            candidate = Answer(
                question_id=record.question_id,
                status="answered",
                value=body.value,
                citations=body.citations,
            )
        except ValueError as exc:
            raise ValidationFailedError("correction does not match the answer contract") from exc

        spec = QuestionSpec(
            question_id=record.question_id,
            question=record.question,
            domain=record.domain,
            section=record.section,
            answer_type=record.answer_type,
            source=record.source,
        )
        grounding = validate_answer(candidate, spec, pool, self._settings.quote_match_threshold)
        if not grounding.passed:
            raise ValidationFailedError(
                "correction failed grounding checks",
                details={"checks": [c.model_dump() for c in grounding.checks if not c.passed]},
            )
        record.status = AnswerStatus.VERIFIED
        record.value = body.value
        record.citations = [
            Citation(
                chunk_id=c.chunk_id,
                page=c.page,
                quote=c.quote,
                document_name=pool.chunks[c.chunk_id].document_name,
            )
            for c in body.citations
        ]
        record.checks = list(grounding.checks)
        record.reviewer_corrected = True
        record.flagged = grounding.flagged or record.flagged
        record.flag_reason = grounding.flag_reason or record.flag_reason
        record.reviewed_by = reviewer
        return record

    async def approve(self, tender_id: str, *, reviewer: str) -> TenderDocument:
        tender = await require_tender(self._tenders, tender_id)
        self._require_review_stage(tender)
        answers = await self._answers.list_for_tender(tender_id)
        unresolved = [
            a.question_id for a in answers if a.flagged and not a.excluded and a.reviewed_at is None
        ]
        if unresolved:
            raise ConflictError(
                f"{len(unresolved)} flagged answer(s) still need review",
                details={"question_ids": unresolved[:100]},
            )

        summaries = await self._summaries.list_for_tender(tender_id)
        by_section: dict[str, list[AnswerRecord]] = {}
        for answer in answers:
            by_section.setdefault(answer.section, []).append(answer)
        revalidated = [SectionSummariser.revalidate(s, by_section.get(s.section, [])) for s in summaries]
        await self._summaries.replace_for_tender(tender_id, revalidated)

        now = datetime.now(UTC)
        await self._tenders.update(
            tender_id,
            {
                "status": TenderStatus.APPROVED.value,
                "approved_by": reviewer,
                "approved_at": now.isoformat(),
                "progress_message": "Approved by reviewer",
            },
        )
        await self._audit.record(
            "review.approved",
            actor=reviewer,
            tender_id=tender_id,
            payload={
                "answers": len(answers),
                "verified": len(verified_for_section(answers)),
                "summaries_revalidated": len(revalidated),
            },
        )
        return await require_tender(self._tenders, tender_id)

    @staticmethod
    def _require_review_stage(tender: TenderDocument) -> None:
        if tender.status != TenderStatus.REVIEW:
            raise ConflictError(f"tender is '{tender.status.value}'; review actions need status 'review'")
