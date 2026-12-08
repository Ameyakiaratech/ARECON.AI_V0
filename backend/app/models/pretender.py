"""Pre-tender (Module 1) domain models: projects, the stage gate, analysis runs and checked answers."""

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.domain import StoredFile


class ProjectStage(StrEnum):
    PRE_TENDER = "pre_tender"  # Module 1 is open; Module 2 is locked
    TENDER = "tender"  # the user chose to participate; Module 2 is unlocked
    CLOSED = "closed"  # the user chose not to participate; it can be reopened


class Decision(StrEnum):
    PARTICIPATE = "participate"
    NOT_PARTICIPATING = "not_participating"
    REOPEN = "reopen"


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class AnswerStatus(StrEnum):
    FOUND = "found"
    NOT_STATED = "not_stated"
    CONFLICTING = "conflicting"


class FlagType(StrEnum):
    RISK = "risk"
    OPPORTUNITY = "opportunity"
    MISSING = "missing"


class DecisionRecord(BaseModel):
    decision: Decision
    reason: str = ""
    decided_by: str
    decided_at: datetime


class ProjectRecord(BaseModel):
    id: str
    name: str
    stage: ProjectStage = ProjectStage.PRE_TENDER
    created_by: str
    created_at: datetime
    updated_at: datetime
    files: list[StoredFile] = Field(default_factory=list)
    latest_run_id: str | None = None
    output_folder: str | None = None
    decisions: list[DecisionRecord] = Field(default_factory=list)


class PreCitation(BaseModel):
    document: str
    page: int
    quote: str


class CheckResult(BaseModel):
    name: str
    passed: bool
    reason: str = ""


class PreAnswer(BaseModel):
    run_id: str
    project_id: str
    question_id: str
    section: str
    question: str
    answer_type: str
    status: AnswerStatus
    value: str | None = None
    normalised: dict[str, Any] | None = None
    citations: list[PreCitation] = Field(default_factory=list)
    checks: list[CheckResult] = Field(default_factory=list)
    changed_from: str | None = None  # earlier value replaced by a corrigendum (latest wins)


class PreRun(BaseModel):
    id: str
    project_id: str
    bank_version: int
    status: RunStatus = RunStatus.QUEUED
    progress_message: str = "Queued for analysis"
    stage: str = "queued"  # queued, parsing, indexing, answering, composing, rendering, done
    progress: int = 0  # percent complete, 0 to 100
    created_by: str
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str | None = None
    llm_calls: int = 0
    document_names: list[str] = Field(default_factory=list)
    question_count: int = 0


class PreQuestion(BaseModel):
    """One fixed key-fact question. Wording and answer type are what Arecon approves."""

    id: str
    section: str
    question: str
    answer_type: str


class PreBankVersion(BaseModel):
    id: str  # "v{version}"
    version: int
    active: bool
    created_by: str
    created_at: datetime
    questions: list[PreQuestion]


class PreReport(BaseModel):
    id: str  # the run id
    project_id: str
    run_id: str
    version: int
    bank_version: int
    model: str
    created_at: datetime
    composed_by: Literal["llm", "template"]
    sha256: str
    pdf_vault_id: str
    content: dict[str, Any]  # the composed report content (verified figures only)
