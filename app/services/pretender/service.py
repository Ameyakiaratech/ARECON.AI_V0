"""Pre-tender (Module 1) application service: projects, uploads, the stage gate, decisions and analysis runs.

The HTTP layer calls this service only. The worker calls ``run_analysis`` for queued runs.
"""

import asyncio
import hashlib
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from app.core.config import Settings
from app.core.errors import (
    AppError,
    ConflictError,
    FileRejectedError,
    ForbiddenError,
    NotFoundError,
    ValidationFailedError,
)
from app.core.security import CurrentUser
from app.db.pretender_repositories import (
    PreAnswerRepository,
    PreBankRepository,
    PreReportRepository,
    PreRunRepository,
    ProjectRepository,
)
from app.models.domain import Role, StoredFile
from app.models.pretender import (
    AnswerStatus,
    Decision,
    DecisionRecord,
    PreAnswer,
    PreBankVersion,
    PreQuestion,
    PreReport,
    PreRun,
    ProjectRecord,
    ProjectStage,
    RunStatus,
)
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.audit import AuditService
from app.services.ingestion.file_vault import FileVault
from app.services.ingestion.gate0 import validate_upload
from app.services.ingestion.parsers import ParsedPage
from app.services.pretender.composer import ReportComposer, verified_facts
from app.services.pretender.extractor import answer_all
from app.services.pretender.index import build_passage_index, embed_index
from app.services.pretender.normalise import derive_indicators, normalise
from app.services.pretender.ocr import parse_pretender_document
from app.services.pretender.outcomes import QuestionOutcome
from app.services.pretender.pdf import render_snapshot_pdf
from app.services.pretender.question_bank import seed_questions, validate_bank
from app.services.pretender.snapshot import build_snapshot
from app.services.reporting.output import OutputWriter

logger = logging.getLogger(__name__)
SYSTEM_ACTOR = "system"
JOB_PREFIX = "pretender:"
MAX_DOCUMENTS_PER_UPLOAD = 10


def job_id_for(run_id: str) -> str:
    return f"{JOB_PREFIX}{run_id}"


def run_id_from_job(job: str) -> str | None:
    return job[len(JOB_PREFIX) :] if job.startswith(JOB_PREFIX) else None


def _now() -> datetime:
    return datetime.now(UTC)


def can_view(user: CurrentUser, project: ProjectRecord) -> bool:
    return user.role != Role.ANALYST or project.created_by == user.username


def can_change(user: CurrentUser, project: ProjectRecord) -> bool:
    return user.role == Role.ADMIN or (user.role == Role.ANALYST and project.created_by == user.username)


@dataclass
class RunView:
    run: PreRun
    answers: list[PreAnswer] = field(default_factory=list)
    snapshot: dict[str, Any] | None = None


@dataclass(frozen=True)
class SnapshotArtifact:
    filename: str
    media_type: str
    content: bytes
    sha256: str


class _ModelBoundGateway:
    """Routes pre-tender calls to PRETENDER_LLM_MODEL when it is set; otherwise to LLM_MODEL."""

    def __init__(self, gateway: LLMGateway, model: str | None) -> None:
        self._gateway = gateway
        self._model = model

    async def complete_json(self, **kwargs: Any) -> Any:
        if self._model:
            kwargs["model"] = self._model
        return await self._gateway.complete_json(**kwargs)


class QuestionBankCache:
    """Question bank held in memory. The active version number is checked on every job, so a newly
    published version is picked up by every worker process without a restart."""

    def __init__(self, repo: PreBankRepository) -> None:
        self._repo = repo
        self._banks: dict[int, PreBankVersion] = {}

    async def active(self) -> PreBankVersion:
        number = await self._repo.active_version_number()
        if number is None:
            raise ValidationFailedError("no pre-tender question bank is published; an admin must publish one")
        if number not in self._banks:
            bank = await self._repo.get(number)
            if bank is None:
                raise ValidationFailedError("the active question bank could not be loaded")
            self._banks = {number: bank}  # keep only the active version in memory
        return self._banks[number]

    async def version(self, number: int) -> PreBankVersion:
        if number in self._banks:
            return self._banks[number]
        bank = await self._repo.get(number)
        if bank is None:
            raise NotFoundError("question bank version not found")
        return bank


class PreTenderService:
    def __init__(
        self,
        *,
        settings: Settings,
        projects: ProjectRepository,
        runs: PreRunRepository,
        answers: PreAnswerRepository,
        reports: PreReportRepository,
        banks: PreBankRepository,
        vault: FileVault,
        gateway: LLMGateway,
        audit: AuditService,
        queue: Any,
        output: OutputWriter,
    ) -> None:
        self._settings = settings
        self._projects = projects
        self._runs = runs
        self._answers = answers
        self._reports = reports
        self._banks = banks
        self._cache = QuestionBankCache(banks)
        self._vault = vault
        self._gateway = gateway
        self._audit = audit
        self._queue = queue
        self._output = output
        self._gateway = gateway
        self._composer = ReportComposer(_ModelBoundGateway(gateway, settings.pretender_llm_model))

    # ---------------------------------------------------------------- projects

    async def create_project(self, *, name: str, user: CurrentUser) -> ProjectRecord:
        now = _now()
        project = ProjectRecord(
            id=str(uuid.uuid4()),
            name=name.strip()[:200] or "Untitled project",
            created_by=user.username,
            created_at=now,
            updated_at=now,
        )
        await self._projects.insert(project)
        await self._audit.record(
            "pretender.project_created", actor=user.username, payload={"project_id": project.id}
        )
        return project

    async def get_project(self, project_id: str, user: CurrentUser) -> ProjectRecord:
        project = await self._projects.get(project_id)
        if project is None:
            raise NotFoundError("project not found")
        if not can_view(user, project):
            raise ForbiddenError("you do not have access to this project")
        return project

    async def list_projects(self, user: CurrentUser) -> list[ProjectRecord]:
        return await self._projects.list_for(user.username if user.role == Role.ANALYST else None)

    async def _owned_for_change(self, project_id: str, user: CurrentUser) -> ProjectRecord:
        project = await self.get_project(project_id, user)
        if not can_change(user, project):
            raise ForbiddenError("only the project owner or an admin can change this project")
        return project

    # ---------------------------------------------------------------- documents

    async def add_documents(
        self, project_id: str, files: list[tuple[str, bytes]], user: CurrentUser
    ) -> ProjectRecord:
        project = await self._owned_for_change(project_id, user)
        if project.stage != ProjectStage.PRE_TENDER:
            raise ConflictError("documents can be added only while the project is in pre-tender analysis")
        if not files:
            raise ValidationFailedError("at least one document is required")
        if len(files) > MAX_DOCUMENTS_PER_UPLOAD:
            raise ValidationFailedError(f"at most {MAX_DOCUMENTS_PER_UPLOAD} documents per upload")
        if len(project.files) + len(files) > self._settings.pretender_max_documents:
            raise ValidationFailedError(
                f"a project can hold at most {self._settings.pretender_max_documents} pre-tender documents"
            )
        stored: list[StoredFile] = []
        for filename, data in files:
            upload = await validate_upload(filename, data, self._settings)
            vault_id = await self._vault.put(
                upload.name, upload.data, kind="pretender_document", tender_id=project.id
            )
            stored.append(
                StoredFile(
                    file_id=uuid.uuid4().hex,
                    name=upload.name,
                    extension=upload.extension,
                    size_bytes=len(upload.data),
                    sha256=hashlib.sha256(upload.data).hexdigest(),
                    vault_id=vault_id,
                )
            )
        updated = [*project.files, *stored]
        await self._projects.update(project.id, {"files": [f.model_dump(mode="json") for f in updated]})
        await self._audit.record(
            "pretender.documents_added",
            actor=user.username,
            payload={"project_id": project.id, "files": [f.name for f in stored]},
        )
        return project.model_copy(update={"files": updated})

    # ---------------------------------------------------------------- analysis runs

    async def start_analysis(self, project_id: str, user: CurrentUser) -> PreRun:
        project = await self._owned_for_change(project_id, user)
        if project.stage != ProjectStage.PRE_TENDER:
            raise ConflictError("analysis runs only while the project is in pre-tender analysis")
        if not project.files:
            raise ValidationFailedError("upload the pre-tender documents before starting the analysis")
        if await self._runs.active_for_project(project_id) is not None:
            raise ConflictError("an analysis is already queued or running for this project")
        bank = await self._cache.active()
        run = PreRun(
            id=str(uuid.uuid4()),
            project_id=project_id,
            bank_version=bank.version,
            created_by=user.username,
            created_at=_now(),
            document_names=[f.name for f in project.files],
            question_count=len(bank.questions),
        )
        await self._runs.insert(run)
        await self._projects.update(project_id, {"latest_run_id": run.id})
        await self._queue.enqueue(job_id_for(run.id))
        await self._audit.record(
            "pretender.run_queued", actor=user.username, payload={"project_id": project_id, "run_id": run.id}
        )
        return run

    async def latest_run(self, project_id: str, user: CurrentUser) -> RunView | None:
        await self.get_project(project_id, user)
        run = await self._runs.latest_for_project(project_id)
        if run is None:
            return None
        view = RunView(run=run)
        if run.status == RunStatus.DONE:
            view.answers = await self._answers.list_for_run(run.id)
            report = await self._reports.latest_for_project(project_id)
            view.snapshot = report.content if report else None
        return view

    async def snapshot_artifact(
        self, project_id: str, fmt: Literal["pdf", "json"], user: CurrentUser
    ) -> SnapshotArtifact:
        await self.get_project(project_id, user)
        report = await self._reports.latest_for_project(project_id)
        if report is None:
            raise NotFoundError("no snapshot has been produced for this project yet")
        if fmt == "json":
            content = json.dumps(report.content, ensure_ascii=False, indent=2, default=str).encode("utf-8")
            return SnapshotArtifact(
                f"pre_tender_snapshot_v{report.version}.json",
                "application/json",
                content,
                hashlib.sha256(content).hexdigest(),
            )
        content = await self._vault.get(report.pdf_vault_id)
        return SnapshotArtifact(
            f"pre_tender_snapshot_v{report.version}.pdf", "application/pdf", content, report.sha256
        )

    async def delete_project(self, project_id: str, confirm_name: str, user: CurrentUser) -> None:
        """Permanently deletes a project and everything stored for it. The typed name must match exactly."""
        project = await self._owned_for_change(project_id, user)
        if confirm_name != project.name:
            raise ValidationFailedError("the project name does not match; nothing was deleted")
        runs = await self._runs.list_for_project(project_id)
        if any(r.status in (RunStatus.QUEUED, RunStatus.RUNNING) for r in runs):
            raise ConflictError("an analysis is queued or running; wait until it finishes before deleting")
        reports = await self._reports.list_for_project(project_id)
        run_ids = [r.id for r in runs]
        await self._answers.delete_for_runs(run_ids)
        await self._reports.delete_for_project(project_id)
        await self._runs.delete_for_project(project_id)
        await self._projects.delete(project_id)
        await self._queue.discard([job_id_for(run_id) for run_id in run_ids])
        for vault_id in [f.vault_id for f in project.files] + [r.pdf_vault_id for r in reports]:
            await self._vault.delete(vault_id)
        if project.output_folder:
            await asyncio.to_thread(self._output.remove_subfolder, project.output_folder, "pre_tender")
        await self._audit.record(
            "pretender.project_deleted",
            actor=user.username,
            payload={
                "project_id": project_id,
                "name": project.name,
                "runs": len(runs),
                "reports": len(reports),
            },
        )

    async def run_analysis(self, run_id: str) -> None:
        """Worker entry point. Records its own failures on the run; never raises."""
        run = await self._runs.get(run_id)
        if run is None:
            logger.error("pre-tender run not found", extra={"run_id": run_id})
            return
        budget = CallBudget(self._settings.llm_max_calls_per_job)
        await self._runs.update(
            run_id,
            {
                "status": RunStatus.RUNNING.value,
                "started_at": _now().isoformat(),
                "progress_message": "Reading documents",
                "stage": "parsing",
                "progress": 5,
            },
        )
        try:
            await self._execute(run, budget)
        except AppError as exc:
            await self._fail(run_id, exc.message, budget)
        except Exception:
            logger.exception("unexpected pre-tender failure", extra={"run_id": run_id})
            await self._fail(run_id, "Unexpected analysis error; see logs", budget)

    async def _execute(self, run: PreRun, budget: CallBudget) -> None:
        project = await self._projects.get(run.project_id)
        if project is None:
            raise NotFoundError("project not found")
        bank = await self._cache.version(run.bank_version)
        questions = bank.questions
        questions_by_id = {q.id: q for q in questions}

        parsed: list[tuple[str, list[ParsedPage]]] = []
        for stored in project.files:
            data = await self._vault.get(stored.vault_id)
            pages = await asyncio.to_thread(parse_pretender_document, stored.extension, data, self._settings)
            parsed.append((stored.name, pages))
        if not any(pages for _, pages in parsed):
            raise FileRejectedError("no text could be read from the pre-tender documents")
        index = build_passage_index(parsed)
        if not index.sentences:
            raise FileRejectedError("no text could be read from the pre-tender documents")
        await self._runs.update(
            run.id,
            {"progress_message": "Indexing and ranking passages", "stage": "indexing", "progress": 15},
        )
        await embed_index(index, list(questions), self._gateway, budget)
        await self._runs.update(
            run.id,
            {"progress_message": "Matching questions to passages", "stage": "answering", "progress": 40},
        )
        outcomes = answer_all(list(questions), index)
        now = _now()
        answers = [self._to_answer(run, questions_by_id[qid], outcome) for qid, outcome in outcomes.items()]
        await self._answers.replace_for_run(run.id, answers)
        answers_by_id = {a.question_id: a for a in answers}

        await self._runs.update(
            run.id,
            {"progress_message": "Composing the snapshot report", "stage": "composing", "progress": 70},
        )
        indicators = derive_indicators(
            answers_by_id, report_date=now, urgent_days=self._settings.pretender_urgent_days
        )
        indicator_text = [json.dumps(value, ensure_ascii=False, default=str) for value in indicators.values()]
        facts = verified_facts(outcomes, questions_by_id)
        composed = await self._composer.compose(
            project_name=project.name,
            facts=facts,
            outcomes=outcomes,
            questions=questions_by_id,
            indicators=indicators,
            indicator_text=indicator_text,
            urgent_days=self._settings.pretender_urgent_days,
            budget=budget,
        )
        view = build_snapshot(
            project_name=project.name,
            report_date=now,
            bank_version=bank.version,
            model=self._settings.llm_model,
            composed_by=composed.composed_by,
            content=composed.content,
            questions=questions_by_id,
            answers=answers_by_id,
            indicators=indicators,
        )
        await self._runs.update(
            run.id, {"progress_message": "Writing the PDF", "stage": "rendering", "progress": 90}
        )
        pdf = await asyncio.to_thread(render_snapshot_pdf, view)
        version = await self._reports.next_version(project.id)
        pdf_vault_id = await self._vault.put(
            f"pre_tender_snapshot_v{version}.pdf", pdf, kind="pretender_report", tender_id=project.id
        )
        snapshot_json = view.model_dump(mode="json")
        folder = project.output_folder or self._output.choose_folder(project.name, project.id)
        await asyncio.to_thread(
            self._output.write,
            f"{folder}/pre_tender",
            {
                f"snapshot_v{version}.pdf": pdf,
                f"analysis_v{version}.json": json.dumps(
                    snapshot_json, ensure_ascii=False, indent=2, default=str
                ).encode("utf-8"),
            },
        )
        await self._reports.insert(
            PreReport(
                id=run.id,
                project_id=project.id,
                run_id=run.id,
                version=version,
                bank_version=bank.version,
                model=self._settings.llm_model,
                created_at=now,
                composed_by=composed.composed_by,
                sha256=hashlib.sha256(pdf).hexdigest(),
                pdf_vault_id=pdf_vault_id,
                content=snapshot_json,
            )
        )
        await self._projects.update(project.id, {"output_folder": folder})
        await self._runs.update(
            run.id,
            {
                "status": RunStatus.DONE.value,
                "finished_at": now.isoformat(),
                "llm_calls": budget.used,
                "progress_message": "Snapshot ready",
                "stage": "done",
                "progress": 100,
            },
        )
        await self._audit.record(
            "pretender.run_done",
            actor=SYSTEM_ACTOR,
            payload={
                "project_id": project.id,
                "run_id": run.id,
                "composed_by": composed.composed_by,
                "rejected": composed.rejected,
                "llm_calls": budget.used,
                "found": sum(1 for a in answers if a.status == AnswerStatus.FOUND),
            },
        )

    @staticmethod
    def _to_answer(run: PreRun, question: PreQuestion, outcome: QuestionOutcome) -> PreAnswer:
        found = outcome.status == AnswerStatus.FOUND
        return PreAnswer(
            run_id=run.id,
            project_id=run.project_id,
            question_id=question.id,
            section=question.section,
            question=question.question,
            answer_type=question.answer_type,
            status=outcome.status,
            value=outcome.value if found or outcome.status == AnswerStatus.CONFLICTING else None,
            normalised=normalise(question.answer_type, outcome.value) if found else None,
            citations=outcome.citations if outcome.status != AnswerStatus.NOT_STATED else [],
            checks=outcome.checks,
            changed_from=outcome.changed_from,
        )

    async def _fail(self, run_id: str, message: str, budget: CallBudget) -> None:
        await self._runs.update(
            run_id,
            {
                "status": RunStatus.FAILED.value,
                "error": message,
                "finished_at": _now().isoformat(),
                "llm_calls": budget.used,
                "progress_message": "Analysis failed",
            },
        )
        await self._audit.record(
            "pretender.run_failed", actor=SYSTEM_ACTOR, payload={"run_id": run_id, "error": message}
        )

    # ---------------------------------------------------------------- decisions and stage gate

    async def decide(
        self, project_id: str, decision: Decision, reason: str, user: CurrentUser
    ) -> ProjectRecord:
        project = await self._owned_for_change(project_id, user)
        stage = project.stage
        if decision == Decision.PARTICIPATE:
            if stage != ProjectStage.PRE_TENDER:
                raise ConflictError("a participate decision is recorded only during pre-tender analysis")
            latest = await self._runs.latest_for_project(project_id)
            if latest is None or latest.status != RunStatus.DONE:
                raise ConflictError("run the pre-tender analysis and read the snapshot before deciding")
            new_stage = ProjectStage.TENDER
        elif decision == Decision.NOT_PARTICIPATING:
            if stage != ProjectStage.PRE_TENDER:
                raise ConflictError("the project is no longer in pre-tender analysis")
            new_stage = ProjectStage.CLOSED
        else:
            if stage != ProjectStage.CLOSED:
                raise ConflictError("only a closed project can be reopened")
            new_stage = ProjectStage.PRE_TENDER

        record = DecisionRecord(
            decision=decision, reason=reason.strip()[:500], decided_by=user.username, decided_at=_now()
        )
        history = [*project.decisions, record]
        await self._projects.update(
            project_id,
            {
                "stage": new_stage.value,
                "decisions": [d.model_dump(mode="json") for d in history],
            },
        )
        await self._audit.record(
            "pretender.decision",
            actor=user.username,
            payload={"project_id": project_id, "decision": decision.value, "stage": new_stage.value},
        )
        return project.model_copy(update={"stage": new_stage, "decisions": history})

    async def require_tender_stage(self, project_id: str, user: CurrentUser) -> ProjectRecord:
        """Module 2 gate: a tender can be attached to a project only after a 'participate' decision."""
        project = await self.get_project(project_id, user)
        if project.stage != ProjectStage.TENDER:
            raise ConflictError(
                "tender analysis is locked for this project until a 'participate' decision is recorded"
            )
        return project

    # ---------------------------------------------------------------- question bank

    async def active_bank(self) -> PreBankVersion | None:
        return await self._banks.active()

    async def publish_bank(self, questions: list[PreQuestion], user: CurrentUser) -> PreBankVersion:
        try:
            validate_bank(questions)
        except ValueError as exc:
            raise ValidationFailedError(str(exc)) from exc
        number = await self._banks.latest_version_number() + 1
        bank = PreBankVersion(
            id=f"v{number}",
            version=number,
            active=True,
            created_by=user.username,
            created_at=_now(),
            questions=questions,
        )
        await self._banks.publish(bank)
        await self._audit.record(
            "pretender.bank_published",
            actor=user.username,
            payload={"version": number, "questions": len(questions)},
        )
        return bank

    async def ensure_default_bank(self) -> None:
        """Publishes version 1 from the workflow document when no version is active yet."""
        if await self._banks.active() is not None:
            return
        bank = PreBankVersion(
            id="v1",
            version=await self._banks.latest_version_number() + 1,
            active=True,
            created_by=SYSTEM_ACTOR,
            created_at=_now(),
            questions=seed_questions(),
        )
        await self._banks.publish(bank)
        logger.info("pre-tender question bank v1 published", extra={"questions": len(bank.questions)})
