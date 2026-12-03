"""Renderers for the report template: HTML (also the PDF source), PDF (WeasyPrint) and DOCX (python-docx).

All three read the design tokens in ``theme.py``, so the report looks the same in every format.
The DOCX layout follows the rules in ``layout.py`` and ``docs/report-layout-rules.md``.
"""

import base64
import io
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.errors import ReportRenderError
from app.services.reporting.charts import flow_diagram_png, section_status_png, status_donut_png
from app.services.reporting.layout import (
    APPROVAL_NUMBER_OFFSET,
    DASHBOARD_NUMBER,
    FIGURE_WIDTH_CM,
    FIRST_REGISTER_NUMBER,
    SUMMARY_NUMBER,
    USABLE_WIDTH_CM,
    Block,
    clean_title,
    section_blocks,
    subsection_titles,
)
from app.services.reporting.model import ReportModel, ReportRow, ReportSection
from app.services.reporting.theme import FONT_STACK, PALETTE, STATUS_FILL, STATUS_LABELS, Status

TEMPLATE_DIR = Path(__file__).parent / "templates"
ASSET_DIR = Path(__file__).parent / "assets"
DEFAULT_LOGO = ASSET_DIR / "kiaratech_logo.png"

_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(["html", "j2"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def _data_uri(data: bytes, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _css_safe(text: str) -> str:
    return text.replace("\\", "").replace('"', "'").replace("\n", " ")


def render_html(model: ReportModel, chart_png: bytes | None, *, logo_path: Path | None = DEFAULT_LOGO) -> str:
    logo_src = _data_uri(logo_path.read_bytes(), "image/png") if logo_path and logo_path.exists() else None
    template = _env.get_template("report.html.j2")
    return template.render(
        model=model,
        chart_src=_data_uri(chart_png, "image/png") if chart_png else None,
        logo_src=logo_src,
        organisation=model.organisation,
        palette=PALETTE.__dict__,
        font_stack=FONT_STACK,
        header_text=_css_safe(f"{model.tender_name} - Tender Analysis Report"),
        status_labels={status.value: label for status, label in STATUS_LABELS.items()},
    )


def render_pdf(html: str) -> bytes:
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as exc:
        raise ReportRenderError(
            "PDF rendering unavailable: WeasyPrint or its native libraries are missing "
            "(on Windows, install the GTK runtime)"
        ) from exc
    try:
        return HTML(string=html).write_pdf()
    except Exception as exc:  # WeasyPrint raises assorted errors for malformed layouts
        raise ReportRenderError("PDF rendering failed") from exc


# ---------------------------------------------------------------------------
# DOCX helpers. python-docx has no API for shading, borders, field codes or repeated header rows,
# so the XML is written here. Child elements are inserted in schema order, which Word requires.
# ---------------------------------------------------------------------------

_TCPR_AFTER_SHADING = ("w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark")
_TCPR_AFTER_BORDERS = ("w:shd",) + _TCPR_AFTER_SHADING
_PPR_AFTER_BORDER = (
    "w:shd",
    "w:tabs",
    "w:suppressAutoHyphens",
    "w:spacing",
    "w:ind",
    "w:contextualSpacing",
    "w:jc",
    "w:outlineLvl",
    "w:rPr",
    "w:sectPr",
    "w:pPrChange",
)
_TBLPR_AFTER_BORDERS = ("w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook")
_TWIPS_PER_CM = 567


def _rgb(hex_colour: str) -> RGBColor:
    value = hex_colour.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def _border_element(tag: str, *, size: int, colour: str, val: str = "single") -> Any:
    element = OxmlElement(tag)
    element.set(qn("w:val"), val)
    if val != "nil":
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), colour.lstrip("#"))
    return element


def _shade(cell: Any, hex_colour: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    for existing in properties.findall(qn("w:shd")):
        properties.remove(existing)  # zebra shading is replaced, never duplicated
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), hex_colour.lstrip("#"))
    properties.insert_element_before(shading, *_TCPR_AFTER_SHADING)


def _cell_borders(cell: Any, sides: dict[str, Any]) -> None:
    properties = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        if side in sides:
            borders.append(sides[side])
    properties.insert_element_before(borders, *_TCPR_AFTER_BORDERS)


def _paragraph_bottom_border(paragraph_properties: Any, hex_colour: str, size_eighths: int) -> None:
    borders = OxmlElement("w:pBdr")
    borders.append(_border_element("w:bottom", size=size_eighths, colour=hex_colour))
    paragraph_properties.insert_element_before(borders, *_PPR_AFTER_BORDER)


def _add_field(paragraph: Any, instruction: str, placeholder: str, colour: str, size: float) -> None:
    """Insert a Word field (PAGE, NUMPAGES) with a visible placeholder so every viewer shows a number."""

    def run_with(element: Any) -> None:
        run = paragraph.add_run()
        run.font.size = Pt(size)
        run.font.color.rgb = _rgb(colour)
        run._r.append(element)

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    run_with(begin)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    run_with(instr)
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    run_with(separate)
    text = paragraph.add_run(placeholder)
    text.font.size = Pt(size)
    text.font.color.rgb = _rgb(colour)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run_with(end)


def _setup_styles(document: Any) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.font.color.rgb = _rgb(PALETTE.text)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    heading_1 = document.styles["Heading 1"]
    heading_1.font.name = "Calibri"
    heading_1.font.size = Pt(15)
    heading_1.font.bold = True
    heading_1.font.color.rgb = _rgb(PALETTE.navy)
    heading_1.paragraph_format.space_before = Pt(0)
    heading_1.paragraph_format.space_after = Pt(10)
    heading_1.paragraph_format.keep_with_next = True
    _paragraph_bottom_border(heading_1.element.get_or_add_pPr(), PALETTE.gold, 12)

    heading_2 = document.styles["Heading 2"]
    heading_2.font.name = "Calibri"
    heading_2.font.size = Pt(11)
    heading_2.font.bold = True
    heading_2.font.color.rgb = _rgb(PALETTE.gold)
    heading_2.paragraph_format.space_before = Pt(12)
    heading_2.paragraph_format.space_after = Pt(5)
    heading_2.paragraph_format.keep_with_next = True

    bullet = document.styles["List Bullet"]
    bullet.font.size = Pt(10)
    bullet.paragraph_format.space_after = Pt(3)

    caption = document.styles["Caption"]
    caption.font.name = "Calibri"
    caption.font.size = Pt(8)
    caption.font.italic = True
    caption.font.bold = False
    caption.font.color.rgb = _rgb(PALETTE.muted)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_before = Pt(3)
    caption.paragraph_format.space_after = Pt(10)


def _setup_document(model: ReportModel) -> Any:
    document = Document()
    _setup_styles(document)
    document.core_properties.title = f"{model.tender_name} - Tender Analysis Report"
    document.core_properties.author = f"{model.organisation} analysis pipeline"

    section = document.sections[0]
    section.page_width = Cm(21.59)  # US Letter, as in the reference report
    section.page_height = Cm(27.94)
    section.left_margin = section.right_margin = Cm(1.9)
    section.top_margin = Cm(2.6)
    section.bottom_margin = Cm(2.0)
    section.header_distance = Cm(1.1)
    section.footer_distance = Cm(1.0)
    section.different_first_page_header_footer = True

    header = section.header.paragraphs[0]
    header.paragraph_format.tab_stops.add_tab_stop(Cm(USABLE_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
    left = header.add_run(f"{model.tender_name} — Tender Analysis Report")
    left.font.size = Pt(7.5)
    left.font.color.rgb = _rgb(PALETTE.muted)
    header.add_run("\t")
    right = header.add_run(model.classification.upper())
    right.bold = True
    right.font.size = Pt(7.5)
    right.font.color.rgb = _rgb(PALETTE.red)
    _paragraph_bottom_border(header._p.get_or_add_pPr(), PALETTE.gold, 6)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Page ").font.size = Pt(7.5)
    _add_field(footer, "PAGE", "1", PALETTE.muted, 7.5)
    footer.add_run(" of ").font.size = Pt(7.5)
    _add_field(footer, "NUMPAGES", "1", PALETTE.muted, 7.5)
    return document


def _prepare_table(table: Any, widths_cm: list[float]) -> None:
    """Fixed column widths, light horizontal rules only and consistent cell padding."""
    table.autofit = False
    for column, width in zip(table.columns, widths_cm, strict=True):
        column.width = Cm(width)
    properties = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "bottom", "insideH"):
        borders.append(_border_element(f"w:{side}", size=4, colour=PALETTE.grid))
    for side in ("left", "right", "insideV"):
        borders.append(_border_element(f"w:{side}", size=0, colour="auto", val="nil"))
    properties.insert_element_before(borders, *_TBLPR_AFTER_BORDERS)
    margins = OxmlElement("w:tblCellMar")
    for side, twips in (("top", 45), ("left", 85), ("bottom", 45), ("right", 85)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(twips))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    properties.insert_element_before(margins, "w:tblLook", "w:tblCaption", "w:tblDescription")


def _row_flags(row: Any, *, header: bool = False, height_cm: float | None = None) -> None:
    properties = row._tr.get_or_add_trPr()
    properties.append(OxmlElement("w:cantSplit"))  # a row never breaks across two pages
    if height_cm is not None:
        height = OxmlElement("w:trHeight")
        height.set(qn("w:val"), str(int(height_cm * _TWIPS_PER_CM)))
        height.set(qn("w:hRule"), "atLeast")
        properties.append(height)
    if header:
        properties.append(OxmlElement("w:tblHeader"))  # header row repeats on every page


def _cell_text(
    cell: Any,
    text: str,
    *,
    bold: bool = False,
    colour: str | None = None,
    size: float = 8.5,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
    italic: bool = False,
) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.05
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.color.rgb = _rgb(colour or PALETTE.text)


def _register_table(document: Any, headers: list[str], widths_cm: list[float]) -> Any:
    table = document.add_table(rows=1, cols=len(headers))
    _prepare_table(table, widths_cm)
    _row_flags(table.rows[0], header=True)
    for cell, header in zip(table.rows[0].cells, headers, strict=True):
        cell.width = Cm(widths_cm[headers.index(header)])
        _shade(cell, PALETTE.navy)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        _cell_text(cell, header, bold=True, colour="#FFFFFF")
    return table


def _add_row(table: Any, values: list[str], widths_cm: list[float], *, zebra: bool) -> Any:
    row = table.add_row()
    _row_flags(row)
    cells = row.cells
    for index, (cell, value) in enumerate(zip(cells, values, strict=True)):
        cell.width = Cm(widths_cm[index])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if zebra:
            _shade(cell, PALETTE.zebra)
        _cell_text(cell, value)
    return cells


class _DocxReport:
    """Builds the DOCX in reading order. Each method is one block of the layout rules."""

    def __init__(self, model: ReportModel, chart_png: bytes | None, logo_path: Path | None) -> None:
        self.model = model
        self.chart_png = chart_png
        self.logo_path = logo_path
        self.document = _setup_document(model)
        self.figure_count = 0
        self.attention_number = FIRST_REGISTER_NUMBER + len(model.sections)
        self.methodology_number = self.attention_number + 1
        self.approval_number = self.attention_number + APPROVAL_NUMBER_OFFSET

    # -- structure ---------------------------------------------------------

    def outline(self) -> list[tuple[int, str]]:
        """Numbered top-level sections in order. The contents page and headings both use it."""
        entries = [(DASHBOARD_NUMBER, "Executive dashboard"), (SUMMARY_NUMBER, "Executive summary")]
        entries += [
            (FIRST_REGISTER_NUMBER + index, section.title)
            for index, section in enumerate(self.model.sections)
        ]
        entries += [
            (self.attention_number, "Items requiring attention"),
            (self.methodology_number, "Methodology and controls"),
            (self.approval_number, "Approval"),
        ]
        return entries

    def build(self) -> bytes:
        self._cover()
        self._document_control()
        self._contents()
        self._dashboard()
        self._executive_summary()
        for index, section in enumerate(self.model.sections):
            self._register_section(FIRST_REGISTER_NUMBER + index, section)
        self._attention()
        self._methodology()
        self._approval()
        buffer = io.BytesIO()
        self.document.save(buffer)
        return buffer.getvalue()

    # -- blocks ------------------------------------------------------------

    def _heading(self, text: str, *, number: int | None = None, page_break: bool = True) -> None:
        paragraph = self.document.add_paragraph(style="Heading 1")
        paragraph.paragraph_format.page_break_before = page_break
        label = f"{number}. {text}" if number is not None else text
        paragraph.add_run(label)

    def _subheading(self, text: str, number: str) -> None:
        self.document.add_paragraph(f"{number} {text}", style="Heading 2")

    def _body(self, text: str, *, muted: bool = False, italic: bool = False) -> None:
        paragraph = self.document.add_paragraph()
        run = paragraph.add_run(text)
        run.italic = italic
        if muted:
            run.font.color.rgb = _rgb(PALETTE.muted)
            run.font.size = Pt(9)

    def _bullets(self, items: list[str]) -> None:
        for item in items:
            paragraph = self.document.add_paragraph(item, style="List Bullet")
            paragraph.paragraph_format.space_after = Pt(3)

    def _figure(self, png: bytes, caption: str, width_cm: float = FIGURE_WIDTH_CM) -> None:
        self.figure_count += 1
        picture = self.document.add_paragraph()
        picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
        picture.paragraph_format.keep_with_next = True
        picture.add_run().add_picture(io.BytesIO(png), width=Cm(width_cm))
        self.document.add_paragraph(f"Figure {self.figure_count}: {caption}", style="Caption")

    def _callout(self, title: str, lines: list[str], *, warn: bool = False) -> None:
        table = self.document.add_table(rows=1, cols=1)
        _prepare_table(table, [USABLE_WIDTH_CM])
        _row_flags(table.rows[0])
        cell = table.rows[0].cells[0]
        cell.width = Cm(USABLE_WIDTH_CM)
        accent = PALETTE.red if warn else PALETTE.gold
        _cell_borders(cell, {"left": _border_element("w:left", size=24, colour=accent)})
        _shade(cell, PALETTE.red_tint if warn else PALETTE.gold_tint)
        _cell_text(cell, title, bold=True, colour=PALETTE.navy, size=9.5)
        for line in lines:
            paragraph = cell.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(2)
            run = paragraph.add_run("• " + line)
            run.font.size = Pt(9)
            run.font.color.rgb = _rgb(PALETTE.text)
        self.document.add_paragraph().paragraph_format.space_after = Pt(4)

    def _cover(self) -> None:
        document = self.document
        if self.logo_path and self.logo_path.exists():
            logo = document.add_paragraph()
            logo.add_run().add_picture(str(self.logo_path), height=Cm(1.6))
            logo.paragraph_format.space_after = Pt(60)
        model = self.model
        for text, size, colour, bold in (
            (model.classification.upper(), 9, PALETTE.red, True),
            (model.title.upper(), 24, PALETTE.navy, True),
            (model.tender_name, 13, PALETTE.navy, True),
            (f"Tender reference {model.control.tender_reference}", 10, PALETTE.text, False),
        ):
            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.space_after = Pt(8)
            run = paragraph.add_run(text)
            run.bold = bold
            run.font.size = Pt(size)
            run.font.color.rgb = _rgb(colour)

        facts = [
            ("Source documents", ", ".join(model.control.source_documents) or "-"),
            (
                "Question bank",
                f"Version {model.control.question_bank_version} (locked)"
                if model.control.question_bank_version
                else "-",
            ),
            ("Approved by", model.control.approved_by),
            ("Approved on", f"{model.control.approved_at:%d %B %Y}" if model.control.approved_at else "-"),
            ("Report date", f"{model.control.report_date:%d %B %Y} - Version {model.control.report_version}"),
            ("Classification", model.classification),
        ]
        widths = [5.2, USABLE_WIDTH_CM - 5.2]
        document.add_paragraph().paragraph_format.space_after = Pt(30)
        table = document.add_table(rows=0, cols=2)
        _prepare_table(table, widths)
        for key, value in facts:
            cells = _add_row(table, [key, value], widths, zebra=False)
            _shade(cells[0], PALETTE.label)
            _cell_text(cells[0], key, bold=True, size=9)
            _cell_text(cells[1], value, size=9)

    def _document_control(self) -> None:
        self._heading("Document control")
        widths = [2.3, 3.0, 8.4, 4.0]
        table = _register_table(self.document, ["Version", "Date", "Description", "Prepared by"], widths)
        _add_row(
            table,
            [
                f"{self.model.control.report_version}.0",
                f"{self.model.control.report_date:%d %b %Y}",
                "Report generated from approved answers and section summaries",
                f"{self.model.organisation} analysis pipeline",
            ],
            widths,
            zebra=False,
        )
        self.document.add_paragraph()
        self._callout(
            "Confidentiality notice",
            [
                "This report and everything in it is strictly confidential and prepared solely for the "
                "internal use of the management of the bidding organisation.",
                "It must not be circulated, copied or disclosed to any third party without prior written "
                "authorisation.",
            ],
            warn=True,
        )

    def _contents(self) -> None:
        self._heading("Contents")
        widths = [2.0, USABLE_WIDTH_CM - 2.0]
        table = _register_table(self.document, ["No.", "Section"], widths)
        for index, (number, title) in enumerate(self.outline()):
            _add_row(table, [str(number), title], widths, zebra=index % 2 == 1)

    def _dashboard(self) -> None:
        model = self.model
        dashboard = model.dashboard
        self._heading("Executive dashboard", number=DASHBOARD_NUMBER)
        self._body(
            f"One-glance view of {dashboard.total_questions} questions across {dashboard.sections} "
            f"sections. Figures count approved answers only."
        )

        self._subheading("Key indicators", f"{DASHBOARD_NUMBER}.1")
        tiles = [
            [
                (str(dashboard.total_questions), "Questions", PALETTE.navy_dark),
                (str(dashboard.answered), "Answered", PALETTE.ochre),
                (str(dashboard.not_found), "Not found", PALETTE.red),
                (str(dashboard.reviewed), "Reviewed", PALETTE.amber),
                (str(dashboard.sections), "Sections", PALETTE.navy_dark),
            ],
            [
                (f"{dashboard.coverage_pct:.1f}%", "Coverage", PALETTE.orange),
                (str(dashboard.attention_items), "Attention", PALETTE.amber),
                (str(dashboard.generated_questions), "Tender-specific", PALETTE.ochre),
                (str(dashboard.summary_sentences_removed), "Facts removed", PALETTE.pink),
                (str(model.control.question_bank_version or "-"), "Bank version", PALETTE.navy_dark),
            ],
        ]
        tile_width = USABLE_WIDTH_CM / 5
        table = self.document.add_table(rows=len(tiles), cols=5)
        _prepare_table(table, [tile_width] * 5)
        for row_index, row in enumerate(tiles):
            _row_flags(table.rows[row_index], height_cm=1.9)
            for col_index, (value, label, fill) in enumerate(row):
                cell = table.rows[row_index].cells[col_index]
                cell.width = Cm(tile_width)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                _shade(cell, fill)
                # White borders separate the tiles visually, as in the reference dashboard.
                _cell_borders(
                    cell,
                    {
                        side: _border_element(f"w:{side}", size=24, colour="FFFFFF")
                        for side in ("top", "left", "bottom", "right")
                    },
                )
                text_colour = PALETTE.text if fill == PALETTE.pink else "#FFFFFF"
                _cell_text(
                    cell, value, bold=True, colour=text_colour, size=16, align=WD_ALIGN_PARAGRAPH.CENTER
                )
                small = cell.add_paragraph()
                small.alignment = WD_ALIGN_PARAGRAPH.CENTER
                small.paragraph_format.space_after = Pt(0)
                tag = small.add_run(label.upper())
                tag.font.size = Pt(6.5)
                tag.font.color.rgb = _rgb(text_colour)
        self.document.add_paragraph().paragraph_format.space_after = Pt(2)

        self._subheading("Status mix", f"{DASHBOARD_NUMBER}.2")
        donut = status_donut_png(dashboard)
        if donut:
            self._figure(donut, "Share of verified, reviewed and not-found answers", width_cm=13.0)

        self._subheading("Coverage by section", f"{DASHBOARD_NUMBER}.3")
        if self.chart_png:
            self._figure(self.chart_png, "Questions per section by status")
        widths = [9.7, 2.0, 2.0, 2.0, 2.0]
        table = _register_table(
            self.document, ["Section", "Questions", "Answered", "Not found", "Coverage"], widths
        )
        for index, section in enumerate(model.sections):
            _add_row(
                table,
                [
                    section.title,
                    str(section.total),
                    str(section.answered),
                    str(section.not_found),
                    f"{section.coverage_pct:.0f}%",
                ],
                widths,
                zebra=index % 2 == 1,
            )

    def _executive_summary(self) -> None:
        dashboard = self.model.dashboard
        self._heading("Executive summary", number=SUMMARY_NUMBER)
        self._body(
            f"{self.model.tender_name} was analysed against a locked question bank. The points below "
            "summarise the outcome; the sections that follow give the evidence for each answer."
        )
        self._subheading("Headline", f"{SUMMARY_NUMBER}.1")
        self._bullets(
            [
                f"{dashboard.total_questions} questions were analysed across {dashboard.sections} sections.",
                f"{dashboard.answered} ({dashboard.coverage_pct:.0f}%) are answered with a page citation.",
                f"{dashboard.not_found} are not found in the tender documents; "
                f"{dashboard.attention_items} items need a reviewer's attention.",
            ]
        )
        findings = [section for section in self.model.sections if section.summary]
        self._subheading("Findings by section", f"{SUMMARY_NUMBER}.2")
        if not findings:
            self._body("No section summaries were produced. See the question register for each section.")
            return
        for section in findings:
            lead = self.document.add_paragraph()
            lead.paragraph_format.space_after = Pt(2)
            lead.paragraph_format.keep_with_next = True
            run = lead.add_run(section.title)
            run.bold = True
            run.font.color.rgb = _rgb(PALETTE.navy)
            self._bullets(section.summary)

    def _register_section(self, number: int, section: ReportSection) -> None:
        self._heading(section.title, number=number)
        scope = f"{section.total} questions: {section.answered} answered, {section.not_found} not found."
        self._body(f"Domain: {section.domain}. {scope}" if section.domain else scope, muted=True)

        blocks = section_blocks(rows=section.total, has_findings=bool(section.summary))
        titles = subsection_titles(blocks)
        sub_number = 0
        for block in blocks:
            if block == Block.LEAD:
                continue
            sub_number += 1
            self._subheading(titles[block], f"{number}.{sub_number}")
            if block == Block.KEY_FINDINGS:
                self._bullets(section.summary)
            elif block == Block.REGISTER_TABLE:
                self._register_rows(section)
            elif block == Block.REGISTER_PARAGRAPHS:
                self._register_paragraphs(section.rows)
            elif block == Block.STATUS_CHART:
                chart = section_status_png(section)
                if chart:
                    self._figure(chart, f"Status profile for {section.title}", width_cm=14.0)

    def _register_rows(self, section: ReportSection) -> None:
        widths = [1.6, 5.0, 6.2, 3.3, 1.6]
        table = _register_table(self.document, ["ID", "Question", "Answer", "Source", "Status"], widths)
        for index, row in enumerate(section.rows):
            cells = _add_row(
                table,
                [
                    row.question_id + (" (new)" if row.generated else ""),
                    row.question,
                    row.answer,
                    row.source,
                    "",
                ],
                widths,
                zebra=index % 2 == 1,
            )
            _shade(cells[4], STATUS_FILL[row.status])
            _cell_text(
                cells[4],
                STATUS_LABELS[row.status],
                bold=True,
                size=7,
                align=WD_ALIGN_PARAGRAPH.CENTER,
            )
            if row.status == Status.NOT_FOUND:
                _cell_text(cells[2], row.answer, colour=PALETTE.red, italic=True)

    def _register_paragraphs(self, rows: list[ReportRow]) -> None:
        for row in rows:
            question = self.document.add_paragraph()
            question.paragraph_format.keep_with_next = True
            question.paragraph_format.space_after = Pt(2)
            id_run = question.add_run(f"{row.question_id}  ")
            id_run.bold = True
            id_run.font.color.rgb = _rgb(PALETTE.navy)
            question.add_run(row.question).bold = True

            answer = self.document.add_paragraph()
            answer.paragraph_format.space_after = Pt(2)
            answer_run = answer.add_run(row.answer)
            if row.status == Status.NOT_FOUND:
                answer_run.italic = True
                answer_run.font.color.rgb = _rgb(PALETTE.red)

            source = self.document.add_paragraph()
            source.paragraph_format.space_after = Pt(10)
            source_run = source.add_run(f"Source: {row.source}   |   Status: {STATUS_LABELS[row.status]}")
            source_run.font.size = Pt(8.5)
            source_run.font.color.rgb = _rgb(PALETTE.muted)

    def _attention(self) -> None:
        self._heading("Items requiring attention", number=self.attention_number)
        self._callout(
            "Reviewer focus",
            [
                "These answers were not found in the documents, or need a corrigendum or a reviewer's "
                "confirmation before they are relied on."
            ],
            warn=True,
        )
        if not self.model.attention:
            self._body("No items require attention. Every answer was verified against its source.")
            return
        self._subheading("Attention register", f"{self.attention_number}.1")
        widths = [1.8, 6.2, 9.7]
        table = _register_table(self.document, ["ID", "Section", "Reason"], widths)
        for index, item in enumerate(self.model.attention):
            _add_row(
                table,
                [item.question_id, clean_title(item.section), item.reason],
                widths,
                zebra=index % 2 == 1,
            )

    def _methodology(self) -> None:
        self._heading("Methodology and controls", number=self.methodology_number)
        self._body("Every answer follows the same gated route from upload to approved report.")
        self._subheading("Verification flow", f"{self.methodology_number}.1")
        self._figure(flow_diagram_png(), "Verification flow from upload to approved report")
        self._subheading("Controls applied", f"{self.methodology_number}.2")
        self._bullets(self.model.methodology)
        self._subheading("Limits", f"{self.methodology_number}.3")
        self._callout(
            "Honest limit",
            [
                "No language model can guarantee that it never produces a wrong sentence. This report "
                "guarantees that unverified output does not reach it: unproven answers are shown as not "
                "found, and every fact carries a page citation that a reviewer can check."
            ],
            warn=True,
        )

    def _approval(self) -> None:
        self._heading("Approval", number=self.approval_number)
        self._body("Sign-off record for this report version.")
        widths = [5.0, 6.2, 3.0, 3.5]
        table = _register_table(self.document, ["Role", "Name", "Date", "Signature"], widths)
        approved_on = f"{self.model.control.approved_at:%d %b %Y}" if self.model.control.approved_at else ""
        rows = [
            [
                "Prepared by",
                f"{self.model.organisation} analysis pipeline",
                f"{self.model.control.report_date:%d %b %Y}",
                "",
            ],
            ["Reviewed and approved by", self.model.control.approved_by, approved_on, ""],
        ]
        for index, values in enumerate(rows):
            cells = _add_row(table, values, widths, zebra=index % 2 == 1)
            table.rows[index + 1].height = Cm(1.4)
            for cell in cells:
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def render_docx(
    model: ReportModel, chart_png: bytes | None, *, logo_path: Path | None = DEFAULT_LOGO
) -> bytes:
    return _DocxReport(model, chart_png, logo_path).build()
