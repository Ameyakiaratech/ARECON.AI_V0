"""Pre-tender (Module 1) routes: projects, pre-tender documents, analysis runs, snapshot, decision.

Module 2 (tender upload) reads the project stage through POST /tenders (form field project_id).
"""

from typing import Annotated, Literal

from fastapi import APIRouter, File, Query, Response, UploadFile
from fastapi.responses import Response as RawResponse

from app.api.deps import AdminDep, AnalystDep, ContainerDep, CurrentUserDep
from app.api.uploads import read_upload
from app.models.pretender import PreBankVersion
from app.schemas.pretender import (
    AnalysisResponse,
    AnswerResponse,
    DecisionRequest,
    DeleteProjectRequest,
    ProjectCreate,
    ProjectResponse,
    PublishBankRequest,
    RunResponse,
)

router = APIRouter(prefix="/projects", tags=["pre-tender"])
bank_router = APIRouter(prefix="/pre-tender/question-bank", tags=["pre-tender"])


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(body: ProjectCreate, container: ContainerDep, user: AnalystDep) -> ProjectResponse:
    project = await container.pretender.create_project(name=body.name, user=user)
    return ProjectResponse.from_domain(project)


@router.get("", response_model=list[ProjectResponse])
async def list_projects(container: ContainerDep, user: CurrentUserDep) -> list[ProjectResponse]:
    projects = await container.pretender.list_projects(user)
    return [ProjectResponse.from_domain(p) for p in projects]


@router.delete("/{project_id}", status_code=200)
async def delete_project(
    project_id: str, body: DeleteProjectRequest, container: ContainerDep, user: AnalystDep
) -> dict[str, str]:
    """Permanently deletes the project, its runs, answers, snapshots and stored files.

    The request must repeat the project name exactly; otherwise nothing is deleted.
    """
    await container.pretender.delete_project(project_id, body.confirm_name, user)
    return {"deleted": project_id}


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, container: ContainerDep, user: CurrentUserDep) -> ProjectResponse:
    return ProjectResponse.from_domain(await container.pretender.get_project(project_id, user))


@router.post("/{project_id}/pre-tender/documents", response_model=ProjectResponse)
async def upload_pre_tender_documents(
    project_id: str,
    container: ContainerDep,
    user: AnalystDep,
    files: Annotated[list[UploadFile], File(description="PDF, DOCX or XLSX pre-tender documents")],
) -> ProjectResponse:
    """Gate 0 checks and encrypted storage. Allowed only while the project is in pre-tender analysis."""
    payloads = [await read_upload(upload, container.settings) for upload in files]
    project = await container.pretender.add_documents(project_id, payloads, user)
    return ProjectResponse.from_domain(project)


@router.post("/{project_id}/pre-tender/analysis", response_model=RunResponse, status_code=202)
async def start_pre_tender_analysis(
    project_id: str, response: Response, container: ContainerDep, user: AnalystDep
) -> RunResponse:
    run = await container.pretender.start_analysis(project_id, user)
    response.headers["Location"] = f"/api/v1/projects/{project_id}/pre-tender/analysis"
    return RunResponse.from_domain(run)


@router.get("/{project_id}/pre-tender/analysis", response_model=AnalysisResponse | None)
async def get_pre_tender_analysis(
    project_id: str, container: ContainerDep, user: CurrentUserDep
) -> AnalysisResponse | None:
    """Latest run for the project. Returns null (200) before the first run, which is a normal state."""
    view = await container.pretender.latest_run(project_id, user)
    if view is None:
        return None
    return AnalysisResponse(
        run=RunResponse.from_domain(view.run),
        answers=[AnswerResponse.from_domain(a) for a in view.answers],
        snapshot=view.snapshot,
    )


@router.get("/{project_id}/pre-tender/report")
async def download_snapshot(
    project_id: str,
    container: ContainerDep,
    user: CurrentUserDep,
    fmt: Annotated[Literal["pdf", "json"], Query(alias="format")] = "pdf",
) -> RawResponse:
    artifact = await container.pretender.snapshot_artifact(project_id, fmt, user)
    return RawResponse(
        content=artifact.content,
        media_type=artifact.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"',
            "X-Report-SHA256": artifact.sha256,
        },
    )


@router.post("/{project_id}/decision", response_model=ProjectResponse)
async def record_decision(
    project_id: str, body: DecisionRequest, container: ContainerDep, user: AnalystDep
) -> ProjectResponse:
    """participate unlocks tender analysis; not_participating closes the project; reopen reopens it."""
    project = await container.pretender.decide(project_id, body.decision, body.reason, user)
    return ProjectResponse.from_domain(project)


@bank_router.get("", response_model=PreBankVersion | None)
async def get_active_question_bank(container: ContainerDep, _admin: AdminDep) -> PreBankVersion | None:
    return await container.pretender.active_bank()


@bank_router.post("", response_model=PreBankVersion, status_code=201)
async def publish_question_bank(
    body: PublishBankRequest, container: ContainerDep, admin: AdminDep
) -> PreBankVersion:
    """Publishes a new version and makes it active. Earlier versions stay for the audit trail."""
    return await container.pretender.publish_bank(body.questions, admin)
