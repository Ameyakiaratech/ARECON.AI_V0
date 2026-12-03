"""Renders the approved report and keeps three copies of each run:

1. the database history (encrypted report in GridFS plus a ReportRecord with its SHA-256);
2. the tender's output folder (plain report and analysis files, one folder per tender);
3. the audit trail (who rendered what, when, with which hash).
"""

import asyncio
import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from app.core.config import Settings
from app.core.errors import ConflictError
from app.db.repositories import AnswerRepository, ReportRepository, SummaryRepository, TenderRepository
from app.models.domain import ReportRecord, TenderStatus
from app.services.audit import AuditService
from app.services.ingestion.file_vault import FileVault
from app.services.reporting.analysis import build_analysis_json, build_analysis_workbook
from app.services.reporting.charts import coverage_chart_png
from app.services.reporting.model import build_report_model
from app.services.reporting.output import OutputWriter
from app.services.reporting.render import DEFAULT_LOGO, render_docx, render_html, render_pdf
from app.services.tenders import require_tender

MEDIA_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@dataclass(frozen=True)
class ReportArtifact:
    filename: str
    media_type: str
    content: bytes
    sha256: str
    version: int
    output_files: tuple[str, ...]


class ReportService:
    def __init__(
        self,
        *,
        tenders: TenderRepository,
        answers: AnswerRepository,
        summaries: SummaryRepository,
        reports: ReportRepository,
        vault: FileVault,
        output: OutputWriter,
        settings: Settings,
        audit: AuditService,
    ) -> None:
        self._tenders = tenders
        self._answers = answers
        self._summaries = summaries
        self._reports = reports
        self._vault = vault
        self._output = output
        self._settings = settings
        self._audit = audit

    async def render(self, tender_id: str, fmt: Literal["pdf", "docx"], *, actor: str) -> ReportArtifact:
        tender = await require_tender(self._tenders, tender_id)
        if tender.status != TenderStatus.APPROVED:
            raise ConflictError("reports can only be generated for approved tenders")

        generated_at = datetime.now(UTC)
        version = await self._reports.next_version(tender_id)
        answers = await self._answers.list_for_tender(tender_id)
        summaries = await self._summaries.list_for_tender(tender_id)
        model = build_report_model(
            tender=tender,
            answers=answers,
            summaries=summaries,
            generated_at=generated_at,
            report_version=version,
            organisation=self._settings.report_organisation,
            classification=self._settings.report_classification,
        )
        digest = hashlib.sha256(model.model_dump_json(exclude={"generated_at"}).encode("utf-8")).hexdigest()

        chart = coverage_chart_png(model.sections)
        logo = self._settings.report_logo_path or DEFAULT_LOGO
        if fmt == "pdf":
            html = render_html(model, chart, logo_path=logo)
            content = await asyncio.to_thread(render_pdf, html)
        else:
            content = await asyncio.to_thread(render_docx, model, chart, logo_path=logo)

        analysis_xlsx = await asyncio.to_thread(build_analysis_workbook, model, answers, summaries)
        analysis_json = build_analysis_json(model, answers, summaries)

        folder = tender.output_folder or self._output.choose_folder(tender.name, tender_id)
        files = {
            f"report_v{version}.{fmt}": content,
            f"analysis_v{version}.xlsx": analysis_xlsx,
            f"analysis_v{version}.json": analysis_json,
        }
        written = await asyncio.to_thread(self._output.write, folder, files)
        if tender.output_folder != folder:
            await self._tenders.update(tender_id, {"output_folder": folder})

        vault_id = await self._vault.put(
            f"report_v{version}.{fmt}", content, kind="report", tender_id=tender_id
        )
        await self._reports.insert(
            ReportRecord(
                tender_id=tender_id,
                version=version,
                format=fmt,
                sha256=digest,
                vault_id=vault_id,
                output_files=written,
                created_by=actor,
                created_at=generated_at,
            )
        )
        await self._audit.record(
            "report.rendered",
            actor=actor,
            tender_id=tender_id,
            payload={"version": version, "format": fmt, "sha256": digest, "output_files": written},
        )
        return ReportArtifact(
            filename=f"{folder}_report_v{version}.{fmt}",
            media_type=MEDIA_TYPES[fmt],
            content=content,
            sha256=digest,
            version=version,
            output_files=tuple(written),
        )
