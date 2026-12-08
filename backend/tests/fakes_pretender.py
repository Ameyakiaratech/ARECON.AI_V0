"""In-memory repositories and a stand-in for the local Ollama gateway, for the pre-tender tests.

No MongoDB or network is used.

The fake gateway provides deterministic embeddings (for ranking) and a scripted narrative (for the report
composer). It never extracts answers: extraction is code and is tested directly.
"""

import re
import zlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.core.errors import LLMGatewayError
from app.models.pretender import (
    PreAnswer,
    PreBankVersion,
    PreReport,
    PreRun,
    ProjectRecord,
)
from app.services.ai.gateway import CallBudget, LLMResult

EMBED_DIMENSIONS = 32
TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass
class PreStore:
    projects: dict[str, ProjectRecord] = field(default_factory=dict)
    runs: dict[str, PreRun] = field(default_factory=dict)
    answers: dict[str, list[PreAnswer]] = field(default_factory=dict)
    reports: list[PreReport] = field(default_factory=list)
    banks: dict[int, PreBankVersion] = field(default_factory=dict)
    jobs: list[str] = field(default_factory=list)


class FakeProjectRepo:
    def __init__(self, store: PreStore) -> None:
        self._s = store

    async def insert(self, project: ProjectRecord) -> None:
        self._s.projects[project.id] = project.model_copy(deep=True)

    async def get(self, project_id: str) -> ProjectRecord | None:
        found = self._s.projects.get(project_id)
        return found.model_copy(deep=True) if found else None

    async def update(self, project_id: str, fields: dict[str, Any]) -> None:
        current = self._s.projects[project_id].model_dump(mode="json")
        current.update(fields)
        self._s.projects[project_id] = ProjectRecord.model_validate(current)

    async def delete(self, project_id: str) -> None:
        self._s.projects.pop(project_id, None)

    async def list_for(self, created_by: str | None) -> list[ProjectRecord]:
        return [p for p in self._s.projects.values() if created_by in (None, p.created_by)]


class FakeRunRepo:
    def __init__(self, store: PreStore) -> None:
        self._s = store

    async def insert(self, run: PreRun) -> None:
        self._s.runs[run.id] = run.model_copy(deep=True)

    async def get(self, run_id: str) -> PreRun | None:
        found = self._s.runs.get(run_id)
        return found.model_copy(deep=True) if found else None

    async def update(self, run_id: str, fields: dict[str, Any]) -> None:
        current = self._s.runs[run_id].model_dump(mode="json")
        current.update(fields)
        self._s.runs[run_id] = PreRun.model_validate(current)

    async def list_for_project(self, project_id: str) -> list[PreRun]:
        return [r for r in self._s.runs.values() if r.project_id == project_id]

    async def delete_for_project(self, project_id: str) -> None:
        for run_id in [k for k, r in self._s.runs.items() if r.project_id == project_id]:
            del self._s.runs[run_id]

    async def latest_for_project(self, project_id: str) -> PreRun | None:
        runs = [r for r in self._s.runs.values() if r.project_id == project_id]
        return max(runs, key=lambda r: r.created_at).model_copy(deep=True) if runs else None

    async def active_for_project(self, project_id: str) -> PreRun | None:
        for run in self._s.runs.values():
            if run.project_id == project_id and run.status in ("queued", "running"):
                return run.model_copy(deep=True)
        return None


class FakeAnswerRepo:
    def __init__(self, store: PreStore) -> None:
        self._s = store

    async def replace_for_run(self, run_id: str, answers: list[PreAnswer]) -> None:
        self._s.answers[run_id] = [a.model_copy(deep=True) for a in answers]

    async def delete_for_runs(self, run_ids: list[str]) -> None:
        for run_id in run_ids:
            self._s.answers.pop(run_id, None)

    async def list_for_run(self, run_id: str) -> list[PreAnswer]:
        return sorted(self._s.answers.get(run_id, []), key=lambda a: a.question_id)


class FakeReportRepo:
    def __init__(self, store: PreStore) -> None:
        self._s = store

    async def insert(self, report: PreReport) -> None:
        self._s.reports.append(report.model_copy(deep=True))

    async def latest_for_project(self, project_id: str) -> PreReport | None:
        matches = [r for r in self._s.reports if r.project_id == project_id]
        return matches[-1].model_copy(deep=True) if matches else None

    async def list_for_project(self, project_id: str) -> list[PreReport]:
        return [r for r in self._s.reports if r.project_id == project_id]

    async def delete_for_project(self, project_id: str) -> None:
        self._s.reports = [r for r in self._s.reports if r.project_id != project_id]

    async def next_version(self, project_id: str) -> int:
        return sum(1 for r in self._s.reports if r.project_id == project_id) + 1


class FakeBankRepo:
    def __init__(self, store: PreStore) -> None:
        self._s = store

    async def active(self) -> PreBankVersion | None:
        for bank in self._s.banks.values():
            if bank.active:
                return bank.model_copy(deep=True)
        return None

    async def active_version_number(self) -> int | None:
        bank = await self.active()
        return bank.version if bank else None

    async def get(self, version: int) -> PreBankVersion | None:
        found = self._s.banks.get(version)
        return found.model_copy(deep=True) if found else None

    async def latest_version_number(self) -> int:
        return max(self._s.banks, default=0)

    async def publish(self, bank: PreBankVersion) -> None:
        for number, existing in list(self._s.banks.items()):
            if existing.active:
                self._s.banks[number] = existing.model_copy(update={"active": False})
        self._s.banks[bank.version] = bank.model_copy(deep=True)


class FakeQueue:
    def __init__(self, store: PreStore) -> None:
        self._s = store

    async def enqueue(self, job_id: str) -> None:
        self._s.jobs.append(job_id)

    async def discard(self, job_ids: list[str]) -> None:
        self._s.jobs = [j for j in self._s.jobs if j not in job_ids]


def embed_text(text: str) -> list[float]:
    """Deterministic bag-of-words vector. Good enough to test ranking, not meaning."""
    vector = [0.0] * EMBED_DIMENSIONS
    for token in TOKEN_RE.findall(text.lower()):
        vector[zlib.crc32(token.encode()) % EMBED_DIMENSIONS] += 1.0
    return vector


class FakeOllama:
    """Stands in for LLMGateway. Embeddings are deterministic; the narrative is scripted."""

    def __init__(
        self,
        *,
        compose_payload: dict[str, Any] | None = None,
        compose_always_invalid: bool = False,
        embed_fails: bool = False,
    ) -> None:
        self._compose_payload = compose_payload
        self._compose_invalid = compose_always_invalid
        self._embed_fails = embed_fails
        self.purposes: list[str] = []
        self.embedded_batches: list[tuple[str, int]] = []

    async def embed(
        self, texts: list[str], *, budget: CallBudget, task: str = "document"
    ) -> list[list[float]]:
        if self._embed_fails:
            raise LLMGatewayError("embedding model unavailable")
        budget.consume()
        self.embedded_batches.append((task, len(texts)))
        return [embed_text(text) for text in texts]

    async def complete_json(
        self, *, system: str, user: str, budget: CallBudget, purpose: str, model: str | None = None
    ) -> LLMResult:
        budget.consume()
        self.purposes.append(purpose)
        payload = self._compose(purpose)
        return LLMResult(payload=payload, raw="", prompt_tokens=0, completion_tokens=0)

    def _compose(self, purpose: str) -> dict[str, Any]:
        if self._compose_invalid:
            return {"headline": "Bid this tender now for 999 crore", "summary": "x", "flags": []}
        return self._compose_payload or {
            "headline": "Pre-tender facts were checked against the uploaded documents",
            "summary": "The documents state the screening facts listed in the sources table.",
            "key_highlights": [{"label": "Estimated project cost", "value_ref": "PT-B01"}],
            "sections": [],
            "flags": [{"type": "missing", "text": "Built-up area is not stated.", "refs": ["PT-C04"]}],
        }


def bank_from(questions: list[Any], *, version: int = 1) -> PreBankVersion:
    return PreBankVersion(
        id=f"v{version}",
        version=version,
        active=True,
        created_by="admin",
        created_at=datetime.now().astimezone(),
        questions=questions,
    )
