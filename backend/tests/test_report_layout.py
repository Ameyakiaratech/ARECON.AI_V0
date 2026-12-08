"""Layout rules for the DOCX report (docs/report-layout-rules.md)."""

import io
import re
from datetime import UTC, datetime

from docx import Document
from docx.oxml.ns import qn

from app.services.reporting.charts import flow_diagram_png, section_status_png, status_donut_png
from app.services.reporting.layout import (
    MIN_ROWS_FOR_CHART,
    Block,
    clean_title,
    section_blocks,
    subsection_titles,
)
from app.services.reporting.model import (
    Dashboard,
    DocumentControl,
    ReportModel,
    ReportRow,
    ReportSection,
)
from app.services.reporting.render import render_docx
from app.services.reporting.theme import Status

NOW = datetime(2026, 10, 13, 9, 0, tzinfo=UTC)


def _row(index: int, status: Status = Status.VERIFIED) -> ReportRow:
    not_found = status == Status.NOT_FOUND
    return ReportRow(
        question_id=f"D1-{index:03d}",
        question=f"Question {index}?",
        answer="Not found in tender documents" if not_found else f"Answer {index}.",
        source="-" if not_found else "Tender.pdf, p. 3",
        generated=index % 3 == 0,
        status=status,
    )


def _section(number: int, name: str, rows: list[ReportRow], summary: list[str]) -> ReportSection:
    answered = sum(1 for r in rows if r.status != Status.NOT_FOUND)
    reviewed = sum(1 for r in rows if r.status == Status.REVIEWED)
    return ReportSection(
        number=number,
        name=name,
        domain="Bid Decision & Governance",
        summary=summary,
        rows=rows,
        answered=answered,
        not_found=len(rows) - answered,
        reviewed=reviewed,
    )


def _model() -> ReportModel:
    sections = [
        # One question: must render as paragraphs, never as a table.
        _section(1, "1. Executive Dashboard", [_row(1)], []),
        # Two questions: a register table, no chart.
        _section(
            2,
            "3. Bid / No-Bid Decision Matrix",
            [_row(2), _row(3, Status.NOT_FOUND)],
            ["The highest weighting is 15 points."],
        ),
        # Enough questions for a status chart.
        _section(
            3,
            "7. Cost Intelligence — Clause Register (Row 4)",
            [_row(i, Status.REVIEWED if i == 6 else Status.VERIFIED) for i in range(4, 9)],
            ["Two clauses carry a cost impact."],
        ),
    ]
    dashboard = Dashboard(
        total_questions=8,
        answered=7,
        not_found=1,
        reviewed=1,
        generated_questions=2,
        sections=3,
        coverage_pct=87.5,
        attention_items=2,
        summary_sentences_removed=0,
    )
    control = DocumentControl(
        report_version=1,
        report_date=NOW,
        tender_reference="tender-1",
        question_bank_version=2,
        source_documents=["Tender.pdf"],
        approved_by="reviewer",
        approved_at=NOW,
    )
    return ReportModel(
        title="Tender Analysis Report",
        subtitle="Executive analysis of tender documents",
        tender_name="RSCDCL Tender",
        tender_id="tender-1",
        classification="Strictly Confidential",
        organisation="Kiaratech Solutions",
        generated_at=NOW,
        dashboard=dashboard,
        control=control,
        sections=sections,
        attention=[],
    )


# -- title cleaning and numbering (R-02, R-03) -----------------------------------------------------


def test_clean_title_removes_question_bank_numbers_and_fixes_dash():
    assert clean_title("3. Bid / No-Bid Decision Matrix") == "Bid / No-Bid Decision Matrix"
    assert clean_title("11.2 Performance Guarantees vs 7. Clause Register") == (
        "Performance Guarantees vs 7. Clause Register"
    )
    assert clean_title("7. Cost Intelligence — Clause Register") == "Cost Intelligence — Clause Register"
    assert clean_title("Already plain") == "Already plain"


def test_model_section_title_is_clean():
    assert _model().sections[1].title == "Bid / No-Bid Decision Matrix"


# -- block selection by content (R-04) -----------------------------------------------------------


def test_single_question_is_paragraphs_not_a_table():
    blocks = section_blocks(rows=1, has_findings=False)
    assert Block.REGISTER_TABLE not in blocks
    assert Block.REGISTER_PARAGRAPHS in blocks


def test_two_or_three_questions_get_a_table_without_a_chart():
    blocks = section_blocks(rows=2, has_findings=True)
    assert blocks == [Block.LEAD, Block.KEY_FINDINGS, Block.REGISTER_TABLE]


def test_larger_sections_get_a_status_chart():
    blocks = section_blocks(rows=MIN_ROWS_FOR_CHART, has_findings=False)
    assert Block.STATUS_CHART in blocks


def test_no_findings_means_no_key_findings_block():
    assert Block.KEY_FINDINGS not in section_blocks(rows=5, has_findings=False)


def test_subsection_titles_follow_the_blocks_present():
    titles = subsection_titles([Block.LEAD, Block.REGISTER_PARAGRAPHS])
    assert titles == {Block.REGISTER_PARAGRAPHS: "Question and answer"}


# -- chart generation (R-07) ---------------------------------------------------------------------


def test_charts_render_as_png():
    model = _model()
    assert status_donut_png(model.dashboard).startswith(b"\x89PNG")
    assert section_status_png(model.sections[2]).startswith(b"\x89PNG")
    assert flow_diagram_png().startswith(b"\x89PNG")


# -- DOCX structure (R-01, R-02, R-05, R-07) ----------------------------------------------------


def _body_order(document):
    """Yield ('heading', text), ('table', table) and ('picture', None) in reading order."""
    body = document.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            style = child.find(qn("w:pPr") + "/" + qn("w:pStyle"))
            text = "".join(t.text or "" for t in child.iter(qn("w:t")))
            if style is not None and style.get(qn("w:val")) == "Heading1":
                yield ("heading", text)
            if child.find(".//" + qn("w:drawing")) is not None:
                yield ("picture", None)
        elif child.tag == qn("w:tbl"):
            yield ("table", child)


def _render() -> Document:
    model = _model()
    data = render_docx(model, status_donut_png(model.dashboard), logo_path=None)
    return Document(io.BytesIO(data))


def test_headings_are_numbered_once_and_in_order():
    headings = [text for kind, text in _body_order(_render()) if kind == "heading"]
    # Document control and Contents are unnumbered front matter (R-02).
    assert headings[:2] == ["Document control", "Contents"]
    numbered = [text for text in headings if re.match(r"^\d+\. ", text)]
    numbers = [int(text.split(".", 1)[0]) for text in numbered]
    assert numbers == list(range(1, len(numbers) + 1))
    assert numbered[:2] == ["1. Executive dashboard", "2. Executive summary"]
    assert not any(re.search(r"\d+\. \d+\. ", text) for text in numbered)
    assert "4. Bid / No-Bid Decision Matrix" in numbered


def test_tables_follow_question_count_per_section():
    tables_by_heading: dict[str, int] = {}
    current = None
    for kind, value in _body_order(_render()):
        if kind == "heading":
            current = value
        elif kind == "table" and current:
            tables_by_heading[current] = tables_by_heading.get(current, 0) + 1
    # Register sections are numbered 3, 4 and 5 in the model above.
    assert "3. Executive Dashboard" not in tables_by_heading  # one question: paragraphs only
    assert tables_by_heading["4. Bid / No-Bid Decision Matrix"] == 1  # two questions: one table
    assert tables_by_heading["5. Cost Intelligence — Clause Register (Row 4)"] == 1  # five questions


def test_every_table_row_is_kept_together_and_register_headers_repeat():
    header_tables = 0
    for kind, table in _body_order(_render()):
        if kind != "table":
            continue
        rows = table.findall(qn("w:tr"))
        for row in rows:
            props = row.find(qn("w:trPr"))
            assert props is not None and props.find(qn("w:cantSplit")) is not None
        header_props = rows[0].find(qn("w:trPr"))
        if header_props.find(qn("w:tblHeader")) is not None:
            header_tables += 1
    # Dashboard coverage table, two register tables, and the approval table all carry a repeating header.
    assert header_tables >= 4


def test_footer_has_page_and_total_page_fields():
    section = _render().sections[0]
    footer_xml = section.footer._element.xml
    assert "PAGE" in footer_xml and "NUMPAGES" in footer_xml
    assert 'w:fldCharType="separate"' in footer_xml


def test_figures_are_captioned_in_order():
    document = _render()
    captions = [p.text for p in document.paragraphs if p.style.name == "Caption"]
    assert captions[0].startswith("Figure 1:")
    assert captions[-1].startswith(f"Figure {len(captions)}:")


def test_renders_without_chart_or_logo():
    data = render_docx(_model(), None, logo_path=None)
    assert data[:2] == b"PK"
