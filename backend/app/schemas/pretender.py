"""HTTP request and response models for the pre-tender (Module 1) API."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.api.schemas import StoredFileResponse
from app.models.pretender import (
    AnswerStatus,
    CheckResult,
    Decision,
    DecisionRecord,
    PreAnswer,
    PreCitation,
    PreQuestion,
    PreRun,
    ProjectRecord,
    ProjectStage,
    RunStatus,
)


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class DecisionRequest(BaseModel):
    decision: Decision
    reason: str = Field(default="", max_length=500)


class ProjectResponse(BaseModel):
    id: str
    name: str
    stage: ProjectStage
    created_by: str
    created_at: datetime
    updated_at: datetime
    files: list[StoredFileResponse]
    latest_run_id: str | None
    decisions: list[DecisionRecord]

    @classmethod
    def from_domain(cls, project: ProjectRecord) -> "ProjectResponse":
        return cls(
            id=project.id,
            name=project.name,
            stage=project.stage,
            created_by=project.created_by,
            created_at=project.created_at,
            updated_at=project.updated_at,
            files=[StoredFileResponse.from_domain(f) for f in project.files],
            latest_run_id=project.latest_run_id,
            decisions=project.decisions,
        )


class RunResponse(BaseModel):
    id: str
    status: RunStatus
    progress_message: str
    bank_version: int
    created_by: str
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    error: str | None
    llm_calls: int
    document_names: list[str]
    question_count: int
    stage: str
    progress: int

    @classmethod
    def from_domain(cls, run: PreRun) -> "RunResponse":
        return cls(**run.model_dump())


class CitationResponse(BaseModel):
    document: str
    page: int
    quote: str

    @classmethod
    def from_domain(cls, citation: PreCitation) -> "CitationResponse":
        return cls(**citation.model_dump())


class AnswerResponse(BaseModel):
    question_id: str
    section: str
    question: str
    answer_type: str
    status: AnswerStatus
    value: str | None
    normalised: dict[str, Any] | None
    citations: list[CitationResponse]
    changed_from: str | None
    checks: list[CheckResult]

    @classmethod
    def from_domain(cls, answer: PreAnswer) -> "AnswerResponse":
        return cls(
            question_id=answer.question_id,
            section=answer.section,
            question=answer.question,
            answer_type=answer.answer_type,
            status=answer.status,
            value=answer.value,
            normalised=answer.normalised,
            citations=[CitationResponse.from_domain(c) for c in answer.citations],
            changed_from=answer.changed_from,
            checks=answer.checks,
        )


class AnalysisResponse(BaseModel):
    run: RunResponse
    answers: list[AnswerResponse]
    snapshot: dict[str, Any] | None = Field(
        default=None, description="Snapshot view (figures, dates, flags, sources) once the run is done"
    )


class DeleteProjectRequest(BaseModel):
    confirm_name: str = Field(description="Must match the project name exactly")


class PublishBankRequest(BaseModel):
    questions: list[PreQuestion] = Field(min_length=1, max_length=200)
