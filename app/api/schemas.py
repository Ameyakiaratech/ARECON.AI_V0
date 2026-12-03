"""HTTP request and response models for the public API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.domain import Role, StoredFile, TenderDocument, TenderStatus


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=12, max_length=256)
    role: Role


class UserResponse(BaseModel):
    username: str
    role: Role


class StoredFileResponse(BaseModel):
    name: str
    extension: str
    size_bytes: int
    sha256: str

    @classmethod
    def from_domain(cls, stored: StoredFile) -> "StoredFileResponse":
        return cls(
            name=stored.name,
            extension=stored.extension,
            size_bytes=stored.size_bytes,
            sha256=stored.sha256,
        )


class TenderResponse(BaseModel):
    id: str
    name: str
    status: TenderStatus
    progress_message: str
    error: str | None
    created_by: str
    created_at: datetime
    updated_at: datetime
    question_bank_version: int | None
    approved_by: str | None
    approved_at: datetime | None
    files: list[StoredFileResponse]

    @classmethod
    def from_domain(cls, tender: TenderDocument) -> "TenderResponse":
        return cls(
            id=tender.id,
            name=tender.name,
            status=tender.status,
            progress_message=tender.progress_message,
            error=tender.error,
            created_by=tender.created_by,
            created_at=tender.created_at,
            updated_at=tender.updated_at,
            question_bank_version=tender.question_bank_version,
            approved_by=tender.approved_by,
            approved_at=tender.approved_at,
            files=[StoredFileResponse.from_domain(f) for f in tender.files],
        )


class SuggestionCreate(BaseModel):
    question: str = Field(min_length=10, max_length=500)
    domain: str = Field(min_length=1, max_length=120)
    section: str = Field(min_length=1, max_length=300)
    answer_type: str = Field(default="text", max_length=20)


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, object] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorBody
