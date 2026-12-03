"""In-memory repositories and a scripted LLM used to exercise the workflow without MongoDB or a network."""

import re
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from app.models.domain import (
    AnswerRecord,
    BankStatus,
    BankVersion,
    ChunkRecord,
    QuestionSpec,
    ReportRecord,
    SectionSummary,
    TenderDocument,
)
from app.services.ai.gateway import CallBudget, LLMResult

EXCERPT_RE = re.compile(r'<excerpt id="([^"]+)" page="(\d+)" document="[^"]*">\n(.*?)\n</excerpt>', re.S)
NUMBER_TOKEN_RE = re.compile(r"\d[\d,./]*")
NUMERIC_TYPES = {"number", "money", "percentage", "duration"}


@dataclass
class FakeStore:
    tenders: dict[str, TenderDocument] = field(default_factory=dict)
    chunks: dict[str, list[ChunkRecord]] = field(default_factory=dict)
    bank_questions: list[QuestionSpec] = field(default_factory=list)
    active_bank: BankVersion | None = None
    tender_questions: dict[str, list[QuestionSpec]] = field(default_factory=dict)
    answers: dict[tuple[str, str], AnswerRecord] = field(default_factory=dict)
    summaries: dict[str, list[SectionSummary]] = field(default_factory=dict)
    reports: list[ReportRecord] = field(default_factory=list)
    audit: list[dict[str, Any]] = field(default_factory=list)


class FakeTenderRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def insert(self, tender: TenderDocument) -> None:
        self._s.tenders[tender.id] = tender

    async def get(self, tender_id: str) -> TenderDocument | None:
        tender = self._s.tenders.get(tender_id)
        return tender.model_copy(deep=True) if tender else None

    async def update(self, tender_id: str, fields: dict[str, Any]) -> None:
        current = self._s.tenders[tender_id].model_dump(mode="json")
        current.update(fields)
        self._s.tenders[tender_id] = TenderDocument.model_validate(current)

    async def list_for(self, created_by: str | None) -> list[TenderDocument]:
        return [t for t in self._s.tenders.values() if created_by in (None, t.created_by)]


class FakeChunkRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def replace_for_tender(self, tender_id: str, chunks: list[ChunkRecord]) -> None:
        self._s.chunks[tender_id] = list(chunks)


class FakeChunkReadRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def find_for_tender(self, tender_id: str) -> list[ChunkRecord]:
        return list(self._s.chunks.get(tender_id, []))

    async def find_by_ids(self, tender_id: str, chunk_ids: list[UUID]) -> dict[UUID, ChunkRecord]:
        wanted = set(chunk_ids)
        return {c.chunk_id: c for c in self._s.chunks.get(tender_id, []) if c.chunk_id in wanted}


class FakeBankRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def active_version(self) -> BankVersion | None:
        return self._s.active_bank

    async def list_questions(self, version: int) -> list[QuestionSpec]:
        return list(self._s.bank_questions)


class FakeTenderQuestionRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def replace_for_tender(self, tender_id: str, questions: list[QuestionSpec]) -> None:
        self._s.tender_questions[tender_id] = list(questions)

    async def list_for_tender(self, tender_id: str) -> list[QuestionSpec]:
        return list(self._s.tender_questions.get(tender_id, []))


class FakeAnswerRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def delete_for_tender(self, tender_id: str) -> None:
        for key in [k for k in self._s.answers if k[0] == tender_id]:
            del self._s.answers[key]

    async def upsert(self, answer: AnswerRecord) -> None:
        self._s.answers[(answer.tender_id, answer.question_id)] = answer

    async def get(self, tender_id: str, question_id: str) -> AnswerRecord | None:
        found = self._s.answers.get((tender_id, question_id))
        return found.model_copy(deep=True) if found else None

    async def list_for_tender(self, tender_id: str) -> list[AnswerRecord]:
        rows = [a.model_copy(deep=True) for (tid, _), a in self._s.answers.items() if tid == tender_id]
        return sorted(rows, key=lambda a: a.question_id)


class FakeSummaryRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def replace_for_tender(self, tender_id: str, summaries: list[SectionSummary]) -> None:
        self._s.summaries[tender_id] = list(summaries)

    async def list_for_tender(self, tender_id: str) -> list[SectionSummary]:
        return list(self._s.summaries.get(tender_id, []))


class FakeReportRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def next_version(self, tender_id: str) -> int:
        return sum(1 for r in self._s.reports if r.tender_id == tender_id) + 1

    async def insert(self, report: ReportRecord) -> None:
        self._s.reports.append(report)


class FakeAuditRepo:
    def __init__(self, store: FakeStore) -> None:
        self._s = store

    async def append(self, event: dict[str, Any]) -> None:
        self._s.audit.append(event)

    async def list_for_tender(self, tender_id: str) -> list[dict[str, Any]]:
        return [e for e in self._s.audit if e.get("tender_id") == tender_id]


class FakeGridFSBucket:
    """In-memory stand-in for gridfs.AsyncGridFSBucket (upload/download only)."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    async def upload_from_stream(self, filename: str, source: Any, **_: Any) -> Any:
        from bson import ObjectId

        oid = ObjectId()
        self.files[str(oid)] = source.read()
        return oid

    async def delete(self, file_id: Any) -> None:
        self.files.pop(str(file_id), None)

    async def download_to_stream(self, file_id: Any, destination: Any, **_: Any) -> None:
        destination.write(self.files[str(file_id)])


class ScriptedLLM:
    """Stands in for LLMGateway. Answers from the excerpts it is given, as a well-behaved model would."""

    def __init__(self, sections_by_domain: dict[str, list[str]]) -> None:
        self._sections = sections_by_domain
        self.calls: list[str] = []

    async def embed(
        self, texts: list[str], *, budget: CallBudget, task: str = "document"
    ) -> list[list[float]]:
        for _ in texts:
            budget.consume()
        return [[1.0, 0.0] for _ in texts]

    async def complete_json(self, *, system: str, user: str, budget: CallBudget, purpose: str) -> LLMResult:
        budget.consume()
        self.calls.append(purpose)
        if purpose.startswith("answer:"):
            payload = self._answer(user)
        elif purpose.startswith("generate:"):
            payload = self._generate(purpose.split(":", 1)[1])
        elif purpose.startswith("summary:"):
            payload = {
                "sentences": [
                    "The section records the evidence reviewed from the notice.",
                    "The section lists 999 items in total.",  # unsupported: Gate 3 must remove it
                ]
            }
        else:
            payload = None
        return LLMResult(payload=payload, raw="", prompt_tokens=0, completion_tokens=0)

    def _generate(self, domain: str) -> dict[str, Any]:
        section = self._sections[domain][0]
        return {
            "questions": [
                {
                    "question": f"What reference number is stated for {domain.lower()} in the notice?",
                    "section": section,
                    "answer_type": "text",
                }
            ]
        }

    @staticmethod
    def _answer(user: str) -> dict[str, Any]:
        question_id = re.search(r"QUESTION_ID: (\S+)", user).group(1)  # type: ignore[union-attr]
        answer_type = re.search(r"EXPECTED_ANSWER_TYPE: (\S+)", user).group(1)  # type: ignore[union-attr]
        excerpt = EXCERPT_RE.search(user)
        not_found = {"question_id": question_id, "status": "not_found", "value": None, "citations": []}
        if excerpt is None:
            return not_found
        chunk_id, page, body = excerpt.groups()
        if answer_type in NUMERIC_TYPES:
            number = NUMBER_TOKEN_RE.search(body)
            if number is None:
                return not_found
            start, end = max(0, number.start() - 25), min(len(body), number.end() + 25)
            quote, value = body[start:end].strip(), number.group(0)
        else:
            quote, value = body[:60].strip(), body[:30].strip()
        return {
            "question_id": question_id,
            "status": "answered",
            "value": value,
            "citations": [{"chunk_id": chunk_id, "page": int(page), "quote": quote}],
        }


def active_bank(profile: Any) -> BankVersion:
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    return BankVersion(
        version=1,
        status=BankStatus.LOCKED,
        source_filename="bank.xlsx",
        question_count=0,
        created_by="admin",
        created_at=now,
        locked_by="admin",
        locked_at=now,
        pattern_profile=profile,
    )
