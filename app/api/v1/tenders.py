from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Query, Response, UploadFile
from fastapi.responses import Response as RawResponse

from app.api.deps import (
    AdminDep,
    AnalystDep,
    AnalystOrReviewerDep,
    ContainerDep,
    CurrentUserDep,
    ReviewerDep,
)
from app.api.schemas import TenderResponse
from app.api.uploads import read_upload
from app.models.domain import AnswerRecord, SectionSummary
from app.schemas.review import AnswerCorrection

router = APIRouter(prefix="/tenders", tags=["tenders"])


@router.post("", response_model=TenderResponse, status_code=202)
async def upload_tender(
    response: Response,
    container: ContainerDep,
    user: AnalystDep,
    files: Annotated[list[UploadFile], File(description="PDF, DOCX or XLSX documents")],
    name: Annotated[str | None, Form(max_length=200)] = None,
    project_id: Annotated[
        str | None, Form(max_length=64, description="Pre-tender project (needs 'participate')")
    ] = None,
) -> TenderResponse:
    """Gate 0 checks, encrypted storage, then the analysis job is queued (202 Accepted).

    A tender linked to a pre-tender project is refused (409) until that project has a 'participate' decision.
    """
    payloads = [await read_upload(upload, container.settings) for upload in files]
    tender = await container.tenders.create(files=payloads, name=name, user=user, project_id=project_id)
    response.headers["Location"] = f"/api/v1/tenders/{tender.id}"
    return TenderResponse.from_domain(tender)


@router.get("", response_model=list[TenderResponse])
async def list_tenders(container: ContainerDep, user: CurrentUserDep) -> list[TenderResponse]:
    tenders = await container.tenders.list_for(user)
    return [TenderResponse.from_domain(t) for t in tenders]


@router.get("/{tender_id}", response_model=TenderResponse)
async def get_tender(tender_id: str, container: ContainerDep, user: CurrentUserDep) -> TenderResponse:
    return TenderResponse.from_domain(await container.tenders.get(tender_id, user))


@router.get("/{tender_id}/audit", response_model=list[dict])
async def list_audit_events(tender_id: str, container: ContainerDep, _admin: AdminDep) -> list[dict]:
    """Full audit trail for a tender: prompts, excerpt references, checks and reviewer actions."""
    await container.tenders.get(tender_id, _admin)  # raises 404 if unknown
    return await container.audit.events_for_tender(tender_id)


@router.get("/{tender_id}/answers", response_model=list[AnswerRecord])
async def list_answers(tender_id: str, container: ContainerDep, _reviewer: ReviewerDep) -> list[AnswerRecord]:
    return await container.review.list_answers(tender_id)


@router.get("/{tender_id}/summaries", response_model=list[SectionSummary])
async def list_summaries(
    tender_id: str, container: ContainerDep, _reviewer: ReviewerDep
) -> list[SectionSummary]:
    return await container.review.list_summaries(tender_id)


@router.patch("/{tender_id}/answers/{question_id}", response_model=AnswerRecord)
async def review_answer(
    tender_id: str,
    question_id: str,
    body: AnswerCorrection,
    container: ContainerDep,
    reviewer: ReviewerDep,
) -> AnswerRecord:
    return await container.review.review_answer(tender_id, question_id, body, reviewer=reviewer.username)


@router.post("/{tender_id}/approve", response_model=TenderResponse)
async def approve_tender(tender_id: str, container: ContainerDep, reviewer: ReviewerDep) -> TenderResponse:
    tender = await container.review.approve(tender_id, reviewer=reviewer.username)
    return TenderResponse.from_domain(tender)


@router.post("/{tender_id}/report")
async def render_report(
    tender_id: str,
    container: ContainerDep,
    user: AnalystOrReviewerDep,
    fmt: Annotated[Literal["pdf", "docx"], Query(alias="format")] = "pdf",
) -> RawResponse:
    artifact = await container.reports.render(tender_id, fmt, actor=user.username)
    return RawResponse(
        content=artifact.content,
        media_type=artifact.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"',
            "X-Report-SHA256": artifact.sha256,
        },
    )
