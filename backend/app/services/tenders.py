"""Tender intake: Gate 0 checks, encrypted storage, job creation and access control."""

import hashlib
from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from app.core.config import Settings
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationFailedError
from app.core.security import CurrentUser
from app.db.pretender_repositories import ProjectRepository
from app.db.repositories import TenderRepository
from app.models.domain import Role, StoredFile, TenderDocument, TenderStatus
from app.models.pretender import ProjectStage
from app.services.audit import AuditService
from app.services.ingestion.file_vault import FileVault
from app.services.ingestion.gate0 import validate_upload
from app.services.pretender.service import can_view as can_view_project

MAX_FILES_PER_TENDER = 25


class JobQueue(Protocol):
    async def enqueue(self, tender_id: str) -> None: ...


async def require_tender(tenders: TenderRepository, tender_id: str) -> TenderDocument:
    tender = await tenders.get(tender_id)
    if tender is None:
        raise NotFoundError("tender not found")
    return tender


def can_view(user: CurrentUser, tender: TenderDocument) -> bool:
    # Analysts see their own tenders; reviewers and admins see all tenders.
    return user.role != Role.ANALYST or tender.created_by == user.username


class TenderService:
    def __init__(
        self,
        *,
        tenders: TenderRepository,
        vault: FileVault,
        settings: Settings,
        audit: AuditService,
        queue: JobQueue,
        projects: ProjectRepository | None = None,
    ) -> None:
        self._tenders = tenders
        self._vault = vault
        self._settings = settings
        self._audit = audit
        self._queue = queue
        self._projects = projects

    async def create(
        self,
        *,
        files: list[tuple[str, bytes]],
        name: str | None,
        user: CurrentUser,
        project_id: str | None = None,
    ) -> TenderDocument:
        if project_id is not None:
            await self._require_tender_stage(project_id, user)
        if not files:
            raise ValidationFailedError("at least one document is required")
        if len(files) > MAX_FILES_PER_TENDER:
            raise ValidationFailedError(f"at most {MAX_FILES_PER_TENDER} documents per tender")

        validated = [await validate_upload(filename, data, self._settings) for filename, data in files]
        tender_id = str(uuid4())
        stored: list[StoredFile] = []
        for upload in validated:
            file_id = uuid4().hex
            vault_id = await self._vault.put(
                upload.name, upload.data, kind="tender_document", tender_id=tender_id
            )
            stored.append(
                StoredFile(
                    file_id=file_id,
                    name=upload.name,
                    extension=upload.extension,
                    size_bytes=len(upload.data),
                    sha256=_sha256(upload.data),
                    vault_id=vault_id,
                )
            )

        now = datetime.now(UTC)
        tender = TenderDocument(
            id=tender_id,
            name=(name or validated[0].name).strip()[:200],
            status=TenderStatus.QUEUED,
            created_by=user.username,
            created_at=now,
            updated_at=now,
            files=stored,
            project_id=project_id,
            progress_message="Queued for processing",
        )
        await self._tenders.insert(tender)
        await self._audit.record(
            "tender.created",
            actor=user.username,
            tender_id=tender_id,
            payload={
                "files": [{"name": f.name, "sha256": f.sha256, "size": f.size_bytes} for f in stored],
                "malware_scan": [u.scan.value for u in validated],
            },
        )
        await self._queue.enqueue(tender_id)
        return tender

    async def _require_tender_stage(self, project_id: str, user: CurrentUser) -> None:
        """Module 2 stage gate: the project must have a 'participate' decision (workflow section 3.2)."""
        if self._projects is None:
            raise ConflictError("pre-tender projects are not available on this server")
        project = await self._projects.get(project_id)
        if project is None:
            raise NotFoundError("project not found")
        if not can_view_project(user, project):
            raise ForbiddenError("you do not have access to this project")
        if project.stage != ProjectStage.TENDER:
            raise ConflictError(
                "tender analysis is locked for this project until a 'participate' decision is recorded"
            )

    async def get(self, tender_id: str, user: CurrentUser) -> TenderDocument:
        tender = await require_tender(self._tenders, tender_id)
        if not can_view(user, tender):
            raise ForbiddenError("you do not have access to this tender")
        return tender

    async def list_for(self, user: CurrentUser) -> list[TenderDocument]:
        scope = user.username if user.role == Role.ANALYST else None
        return await self._tenders.list_for(scope)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
