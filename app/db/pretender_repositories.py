"""MongoDB repositories for the pre-tender module. Deterministic ``_id`` values keep writes idempotent."""

from datetime import UTC, datetime
from typing import Any

from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase

from app.models.pretender import PreAnswer, PreBankVersion, PreReport, PreRun, ProjectRecord


def _now() -> datetime:
    return datetime.now(UTC)


def _strip_id(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is not None:
        doc.pop("_id", None)
    return doc


class ProjectRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["pretender_projects"]

    async def insert(self, project: ProjectRecord) -> None:
        await self._col.insert_one({"_id": project.id, **project.model_dump(mode="json")})

    async def get(self, project_id: str) -> ProjectRecord | None:
        raw = _strip_id(await self._col.find_one({"_id": project_id}))
        return ProjectRecord.model_validate(raw) if raw else None

    async def update(self, project_id: str, fields: dict[str, Any]) -> None:
        await self._col.update_one(
            {"_id": project_id}, {"$set": {**fields, "updated_at": _now().isoformat()}}
        )

    async def delete(self, project_id: str) -> None:
        await self._col.delete_one({"_id": project_id})

    async def list_for(self, created_by: str | None) -> list[ProjectRecord]:
        query = {"created_by": created_by} if created_by else {}
        docs = await self._col.find(query).sort("created_at", DESCENDING).limit(200).to_list(200)
        return [ProjectRecord.model_validate(_strip_id(d)) for d in docs]


class PreRunRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["pretender_runs"]

    async def insert(self, run: PreRun) -> None:
        await self._col.insert_one({"_id": run.id, **run.model_dump(mode="json")})

    async def get(self, run_id: str) -> PreRun | None:
        raw = _strip_id(await self._col.find_one({"_id": run_id}))
        return PreRun.model_validate(raw) if raw else None

    async def update(self, run_id: str, fields: dict[str, Any]) -> None:
        await self._col.update_one({"_id": run_id}, {"$set": fields})

    async def list_for_project(self, project_id: str) -> list[PreRun]:
        docs = await self._col.find({"project_id": project_id}).to_list(None)
        return [PreRun.model_validate(_strip_id(d)) for d in docs]

    async def delete_for_project(self, project_id: str) -> None:
        await self._col.delete_many({"project_id": project_id})

    async def latest_for_project(self, project_id: str) -> PreRun | None:
        raw = await self._col.find_one({"project_id": project_id}, sort=[("created_at", DESCENDING)])
        return PreRun.model_validate(_strip_id(raw)) if raw else None

    async def active_for_project(self, project_id: str) -> PreRun | None:
        raw = await self._col.find_one({"project_id": project_id, "status": {"$in": ["queued", "running"]}})
        return PreRun.model_validate(_strip_id(raw)) if raw else None


class PreAnswerRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["pretender_answers"]

    async def replace_for_run(self, run_id: str, answers: list[PreAnswer]) -> None:
        await self._col.delete_many({"run_id": run_id})
        if answers:
            docs = [{"_id": f"{run_id}:{a.question_id}", **a.model_dump(mode="json")} for a in answers]
            await self._col.insert_many(docs)

    async def delete_for_runs(self, run_ids: list[str]) -> None:
        await self._col.delete_many({"run_id": {"$in": run_ids}})

    async def list_for_run(self, run_id: str) -> list[PreAnswer]:
        docs = await self._col.find({"run_id": run_id}).sort("question_id", ASCENDING).to_list(None)
        return [PreAnswer.model_validate(_strip_id(d)) for d in docs]


class PreReportRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["pretender_reports"]

    async def insert(self, report: PreReport) -> None:
        await self._col.insert_one({"_id": report.run_id, **report.model_dump(mode="json")})

    async def latest_for_project(self, project_id: str) -> PreReport | None:
        raw = await self._col.find_one({"project_id": project_id}, sort=[("created_at", DESCENDING)])
        return PreReport.model_validate(_strip_id(raw)) if raw else None

    async def list_for_project(self, project_id: str) -> list[PreReport]:
        docs = await self._col.find({"project_id": project_id}).to_list(None)
        return [PreReport.model_validate(_strip_id(d)) for d in docs]

    async def delete_for_project(self, project_id: str) -> None:
        await self._col.delete_many({"project_id": project_id})

    async def next_version(self, project_id: str) -> int:
        return await self._col.count_documents({"project_id": project_id}) + 1


class PreBankRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._col: AsyncCollection = db["pretender_question_banks"]

    async def active(self) -> PreBankVersion | None:
        raw = await self._col.find_one({"active": True})
        return PreBankVersion.model_validate(_strip_id(raw)) if raw else None

    async def get(self, version: int) -> PreBankVersion | None:
        raw = _strip_id(await self._col.find_one({"_id": f"v{version}"}))
        return PreBankVersion.model_validate(raw) if raw else None

    async def active_version_number(self) -> int | None:
        raw = await self._col.find_one({"active": True}, projection={"version": 1})
        return int(raw["version"]) if raw else None

    async def latest_version_number(self) -> int:
        raw = await self._col.find_one({}, sort=[("version", DESCENDING)])
        return int(raw["version"]) if raw else 0

    async def publish(self, bank: PreBankVersion) -> None:
        """Makes this version the only active one. Older versions stay for the audit trail."""
        await self._col.update_many({"active": True}, {"$set": {"active": False}})
        await self._col.insert_one({"_id": bank.id, **bank.model_dump(mode="json")})
