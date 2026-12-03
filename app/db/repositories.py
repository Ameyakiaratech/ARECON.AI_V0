"""MongoDB repositories. Each document uses a deterministic ``_id`` so writes are idempotent.

Only ``ChunkReadRepository`` is exposed to the security-layer broker; it has no write methods.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pymongo import DESCENDING
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase

from app.models.domain import (
    AnswerRecord,
    BankStatus,
    BankVersion,
    ChunkRecord,
    QuestionSpec,
    ReportRecord,
    SectionSummary,
    Suggestion,
    TenderDocument,
    UserRecord,
)


def _now() -> datetime:
    return datetime.now(UTC)


def _strip_id(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    doc.pop("_id", None)
    return doc


class TenderRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["tenders"]

    async def insert(self, tender: TenderDocument) -> None:
        await self._col.insert_one({"_id": tender.id, **tender.model_dump(mode="json")})

    async def get(self, tender_id: str) -> TenderDocument | None:
        raw = _strip_id(await self._col.find_one({"_id": tender_id}))
        return TenderDocument.model_validate(raw) if raw else None

    async def update(self, tender_id: str, fields: dict[str, Any]) -> None:
        payload = {**fields, "updated_at": _now().isoformat()}
        await self._col.update_one({"_id": tender_id}, {"$set": payload})

    async def list_for(self, created_by: str | None) -> list[TenderDocument]:
        query = {"created_by": created_by} if created_by else {}
        cursor = self._col.find(query).sort("created_at", DESCENDING).limit(200)
        return [TenderDocument.model_validate(_strip_id(d)) for d in await cursor.to_list(200)]


class ChunkRepository:
    """Write-capable chunk store used by the ingestion pipeline only."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["chunks"]

    async def replace_for_tender(self, tender_id: str, chunks: list[ChunkRecord]) -> None:
        await self._col.delete_many({"tender_id": tender_id})
        if chunks:
            docs = [{"_id": f"{tender_id}:{c.chunk_id}", **c.model_dump(mode="json")} for c in chunks]
            await self._col.insert_many(docs)


class ChunkReadRepository:
    """Read-only view used by the security-layer broker. Deliberately has no write methods."""

    def __init__(self, broker_db: AsyncDatabase) -> None:
        self._col: AsyncCollection = broker_db["chunks"]

    async def find_for_tender(self, tender_id: str) -> list[ChunkRecord]:
        docs = await self._col.find({"tender_id": tender_id}).to_list(None)
        return [ChunkRecord.model_validate(_strip_id(d)) for d in docs]

    async def find_by_ids(self, tender_id: str, chunk_ids: list[UUID]) -> dict[UUID, ChunkRecord]:
        ids = [str(c) for c in chunk_ids]
        docs = await self._col.find({"tender_id": tender_id, "chunk_id": {"$in": ids}}).to_list(None)
        records = [ChunkRecord.model_validate(_strip_id(d)) for d in docs]
        return {r.chunk_id: r for r in records}


class BankRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._versions: AsyncCollection = db["bank_versions"]
        self._questions: AsyncCollection = db["bank_questions"]
        self._suggestions: AsyncCollection = db["bank_suggestions"]

    # --- versions -----------------------------------------------------------
    async def next_version(self) -> int:
        latest = await self._versions.find_one(sort=[("version", DESCENDING)])
        return (latest["version"] if latest else 0) + 1

    async def insert_version(self, version: BankVersion) -> None:
        await self._versions.insert_one({"_id": version.version, **version.model_dump(mode="json")})

    async def get_version(self, version: int) -> BankVersion | None:
        raw = _strip_id(await self._versions.find_one({"_id": version}))
        return BankVersion.model_validate(raw) if raw else None

    async def update_version(self, version: int, fields: dict[str, Any]) -> None:
        await self._versions.update_one({"_id": version}, {"$set": fields})

    async def list_versions(self) -> list[BankVersion]:
        docs = await self._versions.find().sort("version", DESCENDING).to_list(200)
        return [BankVersion.model_validate(_strip_id(d)) for d in docs]

    async def active_version(self) -> BankVersion | None:
        raw = await self._versions.find_one(
            {"status": BankStatus.LOCKED.value}, sort=[("version", DESCENDING)]
        )
        return BankVersion.model_validate(_strip_id(raw)) if raw else None

    # --- questions ----------------------------------------------------------
    async def insert_questions(
        self,
        version: int,
        questions: list[QuestionSpec],
        reference_pages: dict[str, dict[str, int]],
    ) -> None:
        if not questions:
            return
        docs = [
            {
                "_id": f"{version}:{q.question_id}",
                "version": version,
                **q.model_dump(mode="json"),
                "reference_pages": reference_pages.get(q.question_id, {}),
            }
            for q in questions
        ]
        await self._questions.insert_many(docs)

    async def list_questions(self, version: int) -> list[QuestionSpec]:
        docs = await self._questions.find({"version": version}).to_list(None)
        return [QuestionSpec.model_validate(_strip_id(d)) for d in docs]

    async def question_count(self, version: int) -> int:
        return await self._questions.count_documents({"version": version})

    # --- suggestions --------------------------------------------------------
    async def insert_suggestion(self, suggestion: Suggestion) -> None:
        await self._suggestions.insert_one(
            {"_id": suggestion.suggestion_id, **suggestion.model_dump(mode="json")}
        )

    async def get_suggestion(self, suggestion_id: str) -> Suggestion | None:
        raw = _strip_id(await self._suggestions.find_one({"_id": suggestion_id}))
        return Suggestion.model_validate(raw) if raw else None

    async def update_suggestion(self, suggestion_id: str, fields: dict[str, Any]) -> None:
        await self._suggestions.update_one({"_id": suggestion_id}, {"$set": fields})

    async def list_suggestions(self) -> list[Suggestion]:
        docs = await self._suggestions.find().sort("submitted_at", DESCENDING).to_list(200)
        return [Suggestion.model_validate(_strip_id(d)) for d in docs]


class TenderQuestionRepository:
    """Questions generated for a specific tender (source = generated)."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["tender_questions"]

    async def replace_for_tender(self, tender_id: str, questions: list[QuestionSpec]) -> None:
        await self._col.delete_many({"tender_id": tender_id})
        if questions:
            docs = [
                {
                    "_id": f"{tender_id}:{q.question_id}",
                    "tender_id": tender_id,
                    **q.model_dump(mode="json"),
                }
                for q in questions
            ]
            await self._col.insert_many(docs)

    async def list_for_tender(self, tender_id: str) -> list[QuestionSpec]:
        docs = await self._col.find({"tender_id": tender_id}).to_list(None)
        return [QuestionSpec.model_validate(_strip_id(d)) for d in docs]


class AnswerRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["answers"]

    async def upsert(self, answer: AnswerRecord) -> None:
        doc = answer.model_dump(mode="json")
        await self._col.replace_one(
            {"_id": f"{answer.tender_id}:{answer.question_id}"},
            {"_id": f"{answer.tender_id}:{answer.question_id}", **doc},
            upsert=True,
        )

    async def get(self, tender_id: str, question_id: str) -> AnswerRecord | None:
        raw = _strip_id(await self._col.find_one({"_id": f"{tender_id}:{question_id}"}))
        return AnswerRecord.model_validate(raw) if raw else None

    async def list_for_tender(self, tender_id: str) -> list[AnswerRecord]:
        docs = await self._col.find({"tender_id": tender_id}).sort("question_id", 1).to_list(None)
        return [AnswerRecord.model_validate(_strip_id(d)) for d in docs]

    async def delete_for_tender(self, tender_id: str) -> None:
        await self._col.delete_many({"tender_id": tender_id})


class SummaryRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["summaries"]

    async def replace_for_tender(self, tender_id: str, summaries: list[SectionSummary]) -> None:
        await self._col.delete_many({"tender_id": tender_id})
        if summaries:
            docs = [{"_id": f"{tender_id}:{s.section}", **s.model_dump(mode="json")} for s in summaries]
            await self._col.insert_many(docs)

    async def list_for_tender(self, tender_id: str) -> list[SectionSummary]:
        docs = await self._col.find({"tender_id": tender_id}).to_list(None)
        return [SectionSummary.model_validate(_strip_id(d)) for d in docs]


class ReportRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["reports"]

    async def next_version(self, tender_id: str) -> int:
        latest = await self._col.find_one({"tender_id": tender_id}, sort=[("version", DESCENDING)])
        return (latest["version"] if latest else 0) + 1

    async def insert(self, report: ReportRecord) -> None:
        await self._col.insert_one(
            {
                "_id": f"{report.tender_id}:{report.version}:{report.format}",
                **report.model_dump(mode="json"),
            }
        )


class UserRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["users"]

    async def get(self, username: str) -> UserRecord | None:
        raw = _strip_id(await self._col.find_one({"_id": username}))
        return UserRecord.model_validate(raw) if raw else None

    async def insert(self, user: UserRecord) -> None:
        await self._col.insert_one({"_id": user.username, **user.model_dump(mode="json")})


class AuditRepository:
    """Append-only. The application identity should be granted insert/find only (no update/delete)."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["audit_log"]

    async def append(self, event: dict[str, Any]) -> None:
        await self._col.insert_one(event)

    async def list_for_tender(self, tender_id: str) -> list[dict[str, Any]]:
        docs = await self._col.find({"tender_id": tender_id}, {"_id": 0}).sort("ts", 1).to_list(None)
        return docs
