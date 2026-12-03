"""Domain enums and persisted record models shared across layers."""

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class Role(StrEnum):
    ANALYST = "analyst"
    REVIEWER = "reviewer"
    ADMIN = "admin"


class TenderStatus(StrEnum):
    QUEUED = "queued"
    PARSING = "parsing"
    INDEXING = "indexing"
    GENERATING_QUESTIONS = "generating_questions"
    ANSWERING = "answering"
    SUMMARISING = "summarising"
    REVIEW = "review"
    APPROVED = "approved"
    FAILED = "failed"


class AnswerType(StrEnum):
    NUMBER = "number"
    MONEY = "money"
    PERCENTAGE = "percentage"
    DATE = "date"
    DURATION = "duration"
    YES_NO = "yes_no"
    TEXT = "text"


class QuestionSource(StrEnum):
    DATASET = "dataset"
    GENERATED = "generated"


class AnswerStatus(StrEnum):
    VERIFIED = "verified"
    NOT_FOUND = "not_found"


class BankStatus(StrEnum):
    DRAFT = "draft"
    LOCKED = "locked"
    ARCHIVED = "archived"


class SuggestionStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class DocumentKind(StrEnum):
    ORIGINAL = "original"
    CORRIGENDUM = "corrigendum"


class Citation(BaseModel):
    chunk_id: UUID
    page: int = Field(ge=1)
    quote: str = Field(min_length=8, max_length=600)
    document_name: str = ""


class CheckOutcome(BaseModel):
    name: Literal["schema", "citation", "quote", "values", "conflicts"]
    passed: bool
    reason: str = ""


class QuestionSpec(BaseModel):
    question_id: str
    question: str
    domain: str
    section: str
    answer_type: AnswerType
    source: QuestionSource


class StoredFile(BaseModel):
    file_id: str
    name: str
    extension: str
    size_bytes: int
    sha256: str
    vault_id: str  # GridFS id of the encrypted file


class TenderDocument(BaseModel):
    id: str
    name: str
    status: TenderStatus = TenderStatus.QUEUED
    created_by: str
    created_at: datetime
    updated_at: datetime
    files: list[StoredFile] = Field(default_factory=list)
    progress_message: str = ""
    error: str | None = None
    question_bank_version: int | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None
    output_folder: str | None = None  # folder under the output root, named after the tender
    project_id: str | None = None  # set when the tender belongs to a pre-tender project (Module 2)


class ChunkRecord(BaseModel):
    tender_id: str
    chunk_id: UUID
    document_name: str
    document_kind: DocumentKind
    page: int = Field(ge=1)
    text: str
    embedding: list[float] = Field(default_factory=list)


class AnswerRecord(BaseModel):
    tender_id: str
    question_id: str
    question: str
    domain: str
    section: str
    answer_type: AnswerType
    source: QuestionSource
    status: AnswerStatus
    value: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    checks: list[CheckOutcome] = Field(default_factory=list)
    attempts: int = 1
    flagged: bool = False
    flag_reason: str = ""
    excluded: bool = False
    reviewer_corrected: bool = False
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None


class SectionSummary(BaseModel):
    tender_id: str
    section: str
    sentences: list[str] = Field(default_factory=list)
    removed_sentences: int = 0


class PatternProfile(BaseModel):
    """Output of the question-bank pattern analysis (deterministic structure + LLM patterns)."""

    structure: dict[str, object] = Field(default_factory=dict)
    patterns: list[str] = Field(default_factory=list)
    style_rules: list[str] = Field(default_factory=list)
    domain_focus: dict[str, list[str]] = Field(default_factory=dict)


class BankVersion(BaseModel):
    version: int
    status: BankStatus = BankStatus.DRAFT
    source_filename: str
    question_count: int = 0
    created_by: str
    created_at: datetime
    locked_by: str | None = None
    locked_at: datetime | None = None
    pattern_profile: PatternProfile | None = None


class Suggestion(BaseModel):
    suggestion_id: str
    question: str
    domain: str
    section: str
    answer_type: str
    status: SuggestionStatus = SuggestionStatus.PENDING
    rejection_reasons: list[str] = Field(default_factory=list)
    submitted_by: str
    submitted_at: datetime
    approved_into_version: int | None = None


class ReportRecord(BaseModel):
    tender_id: str
    version: int
    format: Literal["pdf", "docx"]
    sha256: str
    vault_id: str  # GridFS id of the encrypted report
    output_files: list[str] = Field(default_factory=list)  # files written to the output folder
    created_by: str
    created_at: datetime


class UserRecord(BaseModel):
    username: str
    password_hash: str
    role: Role
    created_at: datetime
