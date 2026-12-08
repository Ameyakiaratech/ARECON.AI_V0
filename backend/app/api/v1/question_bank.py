"""Question bank administration (admin only): import, expert suggestions, locking and approval."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.api.deps import AdminDep, ContainerDep
from app.api.schemas import SuggestionCreate
from app.api.uploads import read_upload
from app.models.domain import BankVersion, QuestionSpec, Suggestion

router = APIRouter(prefix="/question-bank", tags=["question-bank"])


@router.get("/versions", response_model=list[BankVersion])
async def list_versions(container: ContainerDep, _admin: AdminDep) -> list[BankVersion]:
    return await container.bank.list_versions()


@router.post("/versions", response_model=BankVersion, status_code=201)
async def import_versions(
    container: ContainerDep,
    admin: AdminDep,
    file: Annotated[UploadFile, File(description="Question workbook (.xlsx, sheet 'Questions')")],
) -> BankVersion:
    filename, data = await read_upload(file, container.settings)
    return await container.bank.import_workbook(filename=filename, data=data, actor=admin.username)


@router.get("/versions/{version}", response_model=BankVersion)
async def get_version(version: int, container: ContainerDep, _admin: AdminDep) -> BankVersion:
    return await container.bank.get_version(version)


@router.get("/versions/{version}/questions", response_model=list[QuestionSpec])
async def list_questions(version: int, container: ContainerDep, _admin: AdminDep) -> list[QuestionSpec]:
    return await container.bank.list_questions(version)


@router.post("/versions/{version}/lock", response_model=BankVersion)
async def lock_version(version: int, container: ContainerDep, admin: AdminDep) -> BankVersion:
    """Locks the draft and runs the LLM pattern analysis that drives question generation."""
    return await container.bank.lock(version, actor=admin.username)


@router.post("/suggestions", response_model=Suggestion, status_code=201)
async def submit_suggestion(body: SuggestionCreate, container: ContainerDep, admin: AdminDep) -> Suggestion:
    return await container.bank.submit_suggestion(
        question=body.question,
        domain=body.domain,
        section=body.section,
        answer_type=body.answer_type,
        actor=admin.username,
    )


@router.get("/suggestions", response_model=list[Suggestion])
async def list_suggestions(container: ContainerDep, _admin: AdminDep) -> list[Suggestion]:
    return await container.bank.list_suggestions()


@router.post("/suggestions/{suggestion_id}/approve", response_model=Suggestion)
async def approve_suggestion(suggestion_id: str, container: ContainerDep, admin: AdminDep) -> Suggestion:
    return await container.bank.approve_suggestion(suggestion_id, actor=admin.username)
