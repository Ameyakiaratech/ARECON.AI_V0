"""Per-tender pipeline. Stages only move forward when the previous stage succeeds (PDF section 6).

Gate 0 (at upload) -> Parse -> Index -> Generate questions (Gate 1) -> Ask (Gate 2) -> Summarise
(Gate 3) -> Review (Gate 4, human) -> Approve -> Report.
"""

import asyncio
import logging
from collections import defaultdict

from app.core.config import Settings
from app.core.errors import AppError, FileRejectedError, ValidationFailedError
from app.db.repositories import (
    AnswerRepository,
    BankRepository,
    ChunkRepository,
    SummaryRepository,
    TenderQuestionRepository,
    TenderRepository,
)
from app.models.domain import (
    AnswerRecord,
    ChunkRecord,
    PatternProfile,
    QuestionSpec,
    SectionSummary,
    TenderDocument,
    TenderStatus,
)
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.answering import GroundedAnswerer
from app.services.audit import AuditService
from app.services.ingestion.chunker import build_chunk_records
from app.services.ingestion.file_vault import FileVault
from app.services.ingestion.parsers import parse_document
from app.services.question_bank.generator import GenerationOutcome, QuestionGenerator
from app.services.security.broker import ReadOnlyTenderBroker, TenderIndex
from app.services.summaries import SectionSummariser

logger = logging.getLogger(__name__)
SYSTEM_ACTOR = "system"


class TenderPipeline:
    def __init__(
        self,
        *,
        settings: Settings,
        tenders: TenderRepository,
        chunks: ChunkRepository,
        broker: ReadOnlyTenderBroker,
        bank: BankRepository,
        tender_questions: TenderQuestionRepository,
        answers: AnswerRepository,
        summaries: SummaryRepository,
        vault: FileVault,
        gateway: LLMGateway,
        answerer: GroundedAnswerer,
        generator: QuestionGenerator,
        summariser: SectionSummariser,
        audit: AuditService,
    ) -> None:
        self._settings = settings
        self._tenders = tenders
        self._chunks = chunks
        self._broker = broker
        self._bank = bank
        self._tender_questions = tender_questions
        self._answers = answers
        self._summaries = summaries
        self._vault = vault
        self._gateway = gateway
        self._answerer = answerer
        self._generator = generator
        self._summariser = summariser
        self._audit = audit

    async def run(self, tender_id: str) -> None:
        tender = await self._tenders.get(tender_id)
        if tender is None:
            logger.error("pipeline started for unknown tender", extra={"tender_id": tender_id})
            return
        budget = CallBudget(self._settings.llm_max_calls_per_job)
        try:
            await self._run_stages(tender, budget)
        except AppError as exc:
            await self._fail(tender_id, exc.message)
        except Exception:
            logger.exception("unexpected pipeline failure", extra={"tender_id": tender_id})
            await self._fail(tender_id, "Unexpected processing error; see logs")

    async def _run_stages(self, tender: TenderDocument, budget: CallBudget) -> None:
        tender_id = tender.id

        await self._stage(tender_id, TenderStatus.PARSING, "Parsing and checking documents")
        records = await self._ingest(tender)
        await self._stage(tender_id, TenderStatus.INDEXING, "Embedding document chunks")
        await self._embed_and_store(tender_id, records, budget)

        bank_version = await self._bank.active_version()
        if bank_version is None or bank_version.pattern_profile is None:
            raise ValidationFailedError("no locked question bank; an admin must import and lock one first")
        await self._tenders.update(tender_id, {"question_bank_version": bank_version.version})
        bank_questions = await self._bank.list_questions(bank_version.version)
        if self._settings.question_bank_limit:
            bank_questions = bank_questions[: self._settings.question_bank_limit]
        index = await self._broker.load_index(tender_id)

        await self._stage(
            tender_id, TenderStatus.GENERATING_QUESTIONS, "Generating tender-specific questions"
        )
        generated = await self._generate(
            tender_id, bank_questions, bank_version.pattern_profile, index, budget
        )
        questions = [*bank_questions, *generated]

        await self._stage(tender_id, TenderStatus.ANSWERING, f"Answering {len(questions)} questions")
        await self._answer_all(tender_id, questions, index, budget)

        await self._stage(tender_id, TenderStatus.SUMMARISING, "Writing and fact-checking section summaries")
        await self._summarise(tender_id, budget)

        await self._stage(tender_id, TenderStatus.REVIEW, "Ready for human review")
        await self._audit.record(
            "pipeline.review_ready",
            actor=SYSTEM_ACTOR,
            tender_id=tender_id,
            payload={
                "questions": len(questions),
                "generated": len(generated),
                "llm_calls": budget.used,
            },
        )

    async def _ingest(self, tender: TenderDocument) -> list[ChunkRecord]:
        records: list[ChunkRecord] = []
        for stored in tender.files:
            data = await self._vault.get(stored.vault_id)
            pages = await asyncio.to_thread(parse_document, stored.extension, data, self._settings)
            file_records = build_chunk_records(
                tender_id=tender.id,
                document_name=stored.name,
                pages=pages,
                words=self._settings.chunk_words,
                overlap=self._settings.chunk_overlap_words,
            )
            records.extend(file_records)
            await self._audit.record(
                "tender.document_parsed",
                actor=SYSTEM_ACTOR,
                tender_id=tender.id,
                payload={"file": stored.name, "pages": len(pages), "chunks": len(file_records)},
            )
        if not records:
            raise FileRejectedError("no text could be extracted from the uploaded documents")
        return records

    async def _embed_and_store(self, tender_id: str, records: list[ChunkRecord], budget: CallBudget) -> None:
        vectors = await self._gateway.embed([r.text for r in records], budget=budget)
        embedded = [r.model_copy(update={"embedding": v}) for r, v in zip(records, vectors, strict=True)]
        await self._chunks.replace_for_tender(tender_id, embedded)

    async def _generate(
        self,
        tender_id: str,
        bank_questions: list[QuestionSpec],
        profile: PatternProfile,
        index: TenderIndex,
        budget: CallBudget,
    ) -> list[QuestionSpec]:
        outcome: GenerationOutcome = await self._generator.generate(
            tender_id=tender_id,
            bank_questions=bank_questions,
            profile=profile,
            index=index,
            budget=budget,
        )
        await self._tender_questions.replace_for_tender(tender_id, outcome.accepted)
        await self._audit.record(
            "gate1.generation_result",
            actor=SYSTEM_ACTOR,
            tender_id=tender_id,
            payload={
                "accepted": [q.model_dump(mode="json") for q in outcome.accepted],
                "rejected": outcome.rejected,
            },
        )
        return outcome.accepted

    async def _answer_all(
        self, tender_id: str, questions: list[QuestionSpec], index: TenderIndex, budget: CallBudget
    ) -> None:
        await self._answers.delete_for_tender(tender_id)
        vectors = await self._gateway.embed([q.question for q in questions], budget=budget, task="query")

        async def answer_one(spec: QuestionSpec, vector: list[float]) -> None:
            record: AnswerRecord = await self._answerer.answer(
                tender_id=tender_id,
                spec=spec,
                query_vector=vector,
                index=index,
                budget=budget,
                actor=SYSTEM_ACTOR,
            )
            await self._answers.upsert(record)

        async with asyncio.TaskGroup() as group:
            for spec, vector in zip(questions, vectors, strict=True):
                group.create_task(answer_one(spec, vector))

    async def _summarise(self, tender_id: str, budget: CallBudget) -> None:
        answers = await self._answers.list_for_tender(tender_id)
        by_section: dict[str, list[AnswerRecord]] = defaultdict(list)
        for answer in answers:
            by_section[answer.section].append(answer)

        results: dict[str, SectionSummary] = {}

        async def summarise_one(section: str, section_answers: list[AnswerRecord]) -> None:
            results[section] = await self._summariser.summarise(
                tender_id=tender_id, section=section, answers=section_answers, budget=budget
            )

        async with asyncio.TaskGroup() as group:
            for section, section_answers in sorted(by_section.items()):
                group.create_task(summarise_one(section, section_answers))
        await self._summaries.replace_for_tender(tender_id, list(results.values()))

    async def _stage(self, tender_id: str, status: TenderStatus, message: str) -> None:
        logger.info("tender stage", extra={"tender_id": tender_id, "stage": status.value})
        await self._tenders.update(tender_id, {"status": status.value, "progress_message": message})

    async def _fail(self, tender_id: str, message: str) -> None:
        await self._tenders.update(
            tender_id,
            {
                "status": TenderStatus.FAILED.value,
                "error": message,
                "progress_message": "Processing failed",
            },
        )
        await self._audit.record(
            "pipeline.failed", actor=SYSTEM_ACTOR, tender_id=tender_id, payload={"error": message}
        )
