"""Question bank lifecycle: import (draft) -> expert suggestions -> lock (pattern analysis) -> archive."""

from datetime import UTC, datetime
from uuid import uuid4

from app.core.config import Settings
from app.core.errors import (
    ConflictError,
    LLMNotConfiguredError,
    NotFoundError,
    ValidationFailedError,
)
from app.db.repositories import BankRepository
from app.models.domain import (
    BankStatus,
    BankVersion,
    QuestionSource,
    QuestionSpec,
    Suggestion,
    SuggestionStatus,
)
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.audit import AuditService
from app.services.question_bank.answer_types import resolve_answer_type
from app.services.question_bank.gate1 import check_wording, is_duplicate
from app.services.question_bank.importer import parse_question_workbook
from app.services.question_bank.pattern_analyzer import PatternAnalyzer


def _safe_name(filename: str) -> str:
    return filename.replace("\\", "/").split("/")[-1][:200] or "questions.xlsx"


class QuestionBankService:
    def __init__(
        self,
        *,
        repo: BankRepository,
        analyzer: PatternAnalyzer,
        gateway: LLMGateway,
        settings: Settings,
        audit: AuditService,
    ) -> None:
        self._repo = repo
        self._analyzer = analyzer
        self._gateway = gateway
        self._settings = settings
        self._audit = audit

    async def import_workbook(self, *, filename: str, data: bytes, actor: str) -> BankVersion:
        imported = parse_question_workbook(data)
        number = await self._repo.next_version()
        version = BankVersion(
            version=number,
            status=BankStatus.DRAFT,
            source_filename=_safe_name(filename),
            question_count=len(imported.questions),
            created_by=actor,
            created_at=datetime.now(UTC),
        )
        await self._repo.insert_version(version)
        await self._repo.insert_questions(number, imported.questions, imported.reference_pages)
        await self._audit.record(
            "bank.imported",
            actor=actor,
            payload={"version": number, "questions": len(imported.questions)},
        )
        return version

    async def list_versions(self) -> list[BankVersion]:
        return await self._repo.list_versions()

    async def get_version(self, version: int) -> BankVersion:
        found = await self._repo.get_version(version)
        if found is None:
            raise NotFoundError(f"question bank version {version} not found")
        return found

    async def list_questions(self, version: int) -> list[QuestionSpec]:
        await self.get_version(version)
        return await self._repo.list_questions(version)

    async def lock(self, version: int, *, actor: str) -> BankVersion:
        current = await self.get_version(version)
        if current.status != BankStatus.DRAFT:
            raise ConflictError(f"version {version} is {current.status.value}; only drafts can be locked")
        questions = await self._repo.list_questions(version)
        if not questions:
            raise ValidationFailedError("cannot lock an empty question bank")
        if not self._settings.llm_model:
            raise LLMNotConfiguredError("LLM_MODEL must be configured before locking a question bank")

        budget = CallBudget(self._settings.llm_max_calls_per_job)
        profile = await self._analyzer.analyse(questions, gateway=self._gateway, budget=budget)

        previous = await self._repo.active_version()
        if previous is not None:
            await self._repo.update_version(previous.version, {"status": BankStatus.ARCHIVED.value})
        locked_at = datetime.now(UTC)
        await self._repo.update_version(
            version,
            {
                "status": BankStatus.LOCKED.value,
                "locked_by": actor,
                "locked_at": locked_at.isoformat(),
                "pattern_profile": profile.model_dump(mode="json"),
            },
        )
        await self._audit.record(
            "bank.locked",
            actor=actor,
            payload={
                "version": version,
                "archived_previous": previous.version if previous else None,
            },
        )
        return await self.get_version(version)

    async def submit_suggestion(
        self,
        *,
        question: str,
        domain: str,
        section: str,
        answer_type: str,
        actor: str,
    ) -> Suggestion:
        """Gate 1 for expert suggestions: wording, section mapping and duplicate checks."""
        active = await self._repo.active_version()
        if active is None:
            raise ConflictError("no locked question bank version to validate suggestions against")
        existing = await self._repo.list_questions(active.version)
        allowed_sections = {q.section for q in existing if q.domain == domain}
        reasons = check_wording(question)
        if section not in allowed_sections:
            reasons.append("section is not used by this domain in the locked bank")
        if is_duplicate(question, [q.question for q in existing], self._settings.duplicate_similarity):
            reasons.append("duplicate of an existing question")
        suggestion = Suggestion(
            suggestion_id=uuid4().hex,
            question=question.strip(),
            domain=domain,
            section=section,
            answer_type=resolve_answer_type(answer_type, question).value,
            status=SuggestionStatus.REJECTED if reasons else SuggestionStatus.PENDING,
            rejection_reasons=reasons,
            submitted_by=actor,
            submitted_at=datetime.now(UTC),
        )
        await self._repo.insert_suggestion(suggestion)
        await self._audit.record(
            "bank.suggestion_submitted",
            actor=actor,
            payload={"suggestion_id": suggestion.suggestion_id, "status": suggestion.status.value},
        )
        return suggestion

    async def list_suggestions(self) -> list[Suggestion]:
        return await self._repo.list_suggestions()

    async def approve_suggestion(self, suggestion_id: str, *, actor: str) -> Suggestion:
        suggestion = await self._repo.get_suggestion(suggestion_id)
        if suggestion is None:
            raise NotFoundError("suggestion not found")
        if suggestion.status != SuggestionStatus.PENDING:
            raise ConflictError(f"suggestion is {suggestion.status.value}")
        drafts = [v for v in await self._repo.list_versions() if v.status == BankStatus.DRAFT]
        if not drafts:
            raise ConflictError("create a new draft version (import a workbook) before approving suggestions")
        target = max(drafts, key=lambda v: v.version)
        spec = QuestionSpec(
            question_id=f"SUG-{suggestion.suggestion_id[:8].upper()}",
            question=suggestion.question,
            domain=suggestion.domain,
            section=suggestion.section,
            answer_type=resolve_answer_type(suggestion.answer_type, suggestion.question),
            source=QuestionSource.DATASET,
        )
        await self._repo.insert_questions(target.version, [spec], {})
        await self._repo.update_version(target.version, {"question_count": target.question_count + 1})
        await self._repo.update_suggestion(
            suggestion_id,
            {"status": SuggestionStatus.APPROVED.value, "approved_into_version": target.version},
        )
        await self._audit.record(
            "bank.suggestion_approved",
            actor=actor,
            payload={"suggestion_id": suggestion_id, "version": target.version},
        )
        updated = await self._repo.list_suggestions()
        return next(s for s in updated if s.suggestion_id == suggestion_id)
