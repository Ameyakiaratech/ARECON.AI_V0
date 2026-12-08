"""Composition root: builds every dependency once. Shared by the API process and the analysis worker."""

from dataclasses import dataclass

from gridfs import AsyncGridFSBucket

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.db.mongo import MongoConnection
from app.db.pretender_repositories import (
    PreAnswerRepository,
    PreBankRepository,
    PreReportRepository,
    PreRunRepository,
    ProjectRepository,
)
from app.db.repositories import (
    AnswerRepository,
    AuditRepository,
    BankRepository,
    ChunkReadRepository,
    ChunkRepository,
    ReportRepository,
    SummaryRepository,
    TenderQuestionRepository,
    TenderRepository,
    UserRepository,
)
from app.services.ai.gateway import LLMGateway
from app.services.answering import GroundedAnswerer
from app.services.audit import AuditService
from app.services.auth import AuthService
from app.services.ingestion.file_vault import FileVault
from app.services.jobs import MongoJobQueue
from app.services.pipeline import TenderPipeline
from app.services.pretender.service import PreTenderService
from app.services.question_bank.generator import QuestionGenerator
from app.services.question_bank.pattern_analyzer import PatternAnalyzer
from app.services.question_bank.service import QuestionBankService
from app.services.reporting.output import OutputWriter
from app.services.reporting.service import ReportService
from app.services.review import ReviewService
from app.services.security.broker import ReadOnlyTenderBroker
from app.services.summaries import SectionSummariser
from app.services.tenders import JobQueue, TenderService


@dataclass
class Container:
    settings: Settings
    mongo: MongoConnection
    gateway: LLMGateway
    audit: AuditService
    auth: AuthService
    bank: QuestionBankService
    tenders: TenderService
    review: ReviewService
    reports: ReportService
    pipeline: TenderPipeline
    pretender: PreTenderService
    login_limiter: RateLimiter
    jobs: MongoJobQueue

    async def close(self) -> None:
        await self.gateway.close()
        await self.mongo.close()


def build_container(settings: Settings, *, queue: JobQueue | None = None) -> Container:
    mongo = MongoConnection(settings)
    db = mongo.db
    broker_db = mongo.broker_db

    tenders_repo = TenderRepository(db)
    chunks_repo = ChunkRepository(db)
    bank_repo = BankRepository(db)
    tender_questions_repo = TenderQuestionRepository(db)
    answers_repo = AnswerRepository(db)
    summaries_repo = SummaryRepository(db)
    reports_repo = ReportRepository(db)
    users_repo = UserRepository(db)
    audit_repo = AuditRepository(db)
    projects_repo = ProjectRepository(db)
    pre_runs_repo = PreRunRepository(db)
    pre_answers_repo = PreAnswerRepository(db)
    pre_reports_repo = PreReportRepository(db)
    pre_banks_repo = PreBankRepository(db)

    audit = AuditService(audit_repo)
    jobs = MongoJobQueue(db["jobs"])
    vault = FileVault(
        AsyncGridFSBucket(db, bucket_name="tender_files"),
        settings.file_encryption_key.get_secret_value(),
    )
    gateway = LLMGateway(settings)
    broker = ReadOnlyTenderBroker(ChunkReadRepository(broker_db))

    answerer = GroundedAnswerer(gateway=gateway, settings=settings, audit=audit)
    generator = QuestionGenerator(gateway=gateway, settings=settings)
    summariser = SectionSummariser(gateway=gateway, settings=settings)

    pipeline = TenderPipeline(
        settings=settings,
        tenders=tenders_repo,
        chunks=chunks_repo,
        broker=broker,
        bank=bank_repo,
        tender_questions=tender_questions_repo,
        answers=answers_repo,
        summaries=summaries_repo,
        vault=vault,
        gateway=gateway,
        answerer=answerer,
        generator=generator,
        summariser=summariser,
        audit=audit,
    )

    return Container(
        settings=settings,
        mongo=mongo,
        gateway=gateway,
        audit=audit,
        auth=AuthService(users_repo, settings),
        bank=QuestionBankService(
            repo=bank_repo,
            analyzer=PatternAnalyzer(),
            gateway=gateway,
            settings=settings,
            audit=audit,
        ),
        tenders=TenderService(
            tenders=tenders_repo,
            vault=vault,
            settings=settings,
            audit=audit,
            queue=queue or jobs,
            projects=projects_repo,
        ),
        review=ReviewService(
            tenders=tenders_repo,
            answers=answers_repo,
            summaries=summaries_repo,
            broker=broker,
            settings=settings,
            audit=audit,
        ),
        reports=ReportService(
            tenders=tenders_repo,
            answers=answers_repo,
            summaries=summaries_repo,
            reports=reports_repo,
            vault=vault,
            output=OutputWriter(settings.output_dir),
            settings=settings,
            audit=audit,
        ),
        pipeline=pipeline,
        pretender=PreTenderService(
            settings=settings,
            projects=projects_repo,
            runs=pre_runs_repo,
            answers=pre_answers_repo,
            reports=pre_reports_repo,
            banks=pre_banks_repo,
            vault=vault,
            gateway=gateway,
            audit=audit,
            queue=queue or jobs,
            output=OutputWriter(settings.output_dir),
        ),
        login_limiter=RateLimiter(settings.login_rate_limit_per_minute),
        jobs=jobs,
    )
