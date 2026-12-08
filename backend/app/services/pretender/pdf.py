"""Pre-tender Snapshot PDF (ReportLab). Layout only: every value comes from the SnapshotView.

ReportLab is used instead of WeasyPrint because it needs no native GTK libraries on Windows.
"""

import io
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Line, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.pretender import AnswerStatus
from app.services.pretender.snapshot import Entry, Indicator, SnapshotView

NAVY = colors.HexColor("#1F3864")
TEAL = colors.HexColor("#0F766E")
GOLD = colors.HexColor("#C9972F")
INK = colors.HexColor("#1D2939")
MUTED = colors.HexColor("#667085")
GRID = colors.HexColor("#D0D5DD")
ZEBRA = colors.HexColor("#F9FAFB")
PANEL = colors.HexColor("#F2F4F7")
TILE_TINT = colors.HexColor("#EEF4FB")
RISK = colors.HexColor("#B42318")
RISK_TINT = colors.HexColor("#FEF3F2")
OPPORTUNITY = colors.HexColor("#067647")
OPPORTUNITY_TINT = colors.HexColor("#ECFDF3")
MISSING = colors.HexColor("#B54708")
MISSING_TINT = colors.HexColor("#FFFAEB")
MARGIN = 16 * mm
CONTENT_WIDTH = A4[0] - 2 * MARGIN

FLAG_STYLE = {
    "risk": (RISK, RISK_TINT, "RISK"),
    "opportunity": (OPPORTUNITY, OPPORTUNITY_TINT, "OPPORTUNITY"),
    "missing": (MISSING, MISSING_TINT, "MISSING"),
}
STATUS_TEXT = {
    AnswerStatus.FOUND: ("Found", OPPORTUNITY),
    AnswerStatus.CONFLICTING: ("Conflicting", RISK),
    AnswerStatus.NOT_STATED: ("Not stated", MUTED),
}


def _register_fonts() -> tuple[str, str]:
    """Arial when Windows provides it (it contains the rupee sign); otherwise the built-in Helvetica."""
    regular = Path(r"C:\Windows\Fonts\arial.ttf")
    bold = Path(r"C:\Windows\Fonts\arialbd.ttf")
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("Arial", str(regular)))
        pdfmetrics.registerFont(TTFont("Arial-Bold", str(bold)))
        return "Arial", "Arial-Bold"
    return "Helvetica", "Helvetica-Bold"


REGULAR, BOLD = _register_fonts()
RUPEE_OK = REGULAR == "Arial"


def _text(value: str) -> str:
    """Escapes markup and substitutes the rupee sign when the fallback font lacks it."""
    safe = escape(value)
    return safe if RUPEE_OK else safe.replace("\u20b9", "Rs.")


def _styles() -> dict[str, ParagraphStyle]:
    return {
        "title": ParagraphStyle("title", fontName=BOLD, fontSize=22, leading=26, textColor=colors.white),
        "kicker": ParagraphStyle(
            "kicker", fontName=BOLD, fontSize=8, leading=10, textColor=colors.HexColor("#CFE7E4")
        ),
        "meta": ParagraphStyle("meta", fontName=REGULAR, fontSize=8.5, leading=12, textColor=colors.white),
        "h2": ParagraphStyle(
            "h2", fontName=BOLD, fontSize=12, leading=15, textColor=NAVY, spaceBefore=10, spaceAfter=5
        ),
        "body": ParagraphStyle("body", fontName=REGULAR, fontSize=9.5, leading=13.5, textColor=INK),
        "lead": ParagraphStyle("lead", fontName=BOLD, fontSize=11, leading=15, textColor=NAVY),
        "small": ParagraphStyle("small", fontName=REGULAR, fontSize=7.8, leading=10.5, textColor=MUTED),
        "label": ParagraphStyle("label", fontName=BOLD, fontSize=7, leading=9, textColor=MUTED),
        "value": ParagraphStyle("value", fontName=BOLD, fontSize=12, leading=15, textColor=NAVY),
        "cell": ParagraphStyle("cell", fontName=REGULAR, fontSize=8.2, leading=10.8, textColor=INK),
        "cell_bold": ParagraphStyle("cell_bold", fontName=BOLD, fontSize=8.2, leading=10.8, textColor=INK),
        "head": ParagraphStyle("head", fontName=BOLD, fontSize=8, leading=10, textColor=colors.white),
        "chip": ParagraphStyle("chip", fontName=REGULAR, fontSize=8.2, leading=10.5, textColor=INK),
        "disclaimer": ParagraphStyle("disclaimer", fontName=BOLD, fontSize=8, leading=11, textColor=NAVY),
    }


def _date_label(iso: str | None) -> str:
    if not iso:
        return "Not stated"
    return date.fromisoformat(iso).strftime("%d %b %Y")


def _value_cell(entry: Entry, styles: dict[str, ParagraphStyle]) -> Paragraph:
    style = (
        styles["cell"]
        if entry.status != AnswerStatus.NOT_STATED
        else ParagraphStyle("muted", parent=styles["cell"], textColor=MUTED, fontName=REGULAR)
    )
    return Paragraph(_text(entry.value), style)


def _status_cell(entry: Entry, styles: dict[str, ParagraphStyle]) -> Paragraph:
    label, colour = STATUS_TEXT[entry.status]
    return Paragraph(
        f'<font color="{colour.hexval().replace("0x", "#")}"><b>{label}</b></font>', styles["cell"]
    )


def _kpi_tiles(figures: list[Entry], styles: dict[str, ParagraphStyle], indicators: list[Indicator]) -> Table:
    """Six figure tiles in a 3 x 2 grid. The bid deadline tile carries the days-left indicator."""
    urgent = {i.label: i for i in indicators}
    cells = []
    for entry in figures:
        if entry.status != AnswerStatus.FOUND:
            value_block = Paragraph("Not stated in documents", styles["small"])
        else:
            text = _date_label(entry.date) if entry.question_id == "PT-D05" and entry.date else entry.value
            if entry.question_id == "PT-D05" and "Bid deadline" in urgent:
                text = f"{text}  ·  {urgent['Bid deadline'].value}"
            value_block = Paragraph(_text(text), styles["value"])
        cells.append(
            [
                Paragraph(_text(entry.label.upper()), styles["label"]),
                value_block,
                Paragraph(_text(entry.source), styles["small"]),
            ]
        )
    rows = [cells[0:3], cells[3:6]]
    tile_width = (CONTENT_WIDTH - 8 * mm) / 3
    table = Table(rows, colWidths=[tile_width] * 3, hAlign="LEFT")
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("BOX", (0, 0), (-1, -1), 0, colors.white),
        ("INNERGRID", (0, 0), (-1, -1), 4, colors.white),
    ]
    for row in range(2):
        for col in range(3):
            style.append(("BACKGROUND", (col, row), (col, row), TILE_TINT))
            style.append(("LINEBEFORE", (col, row), (col, row), 2.5, NAVY))
    table.setStyle(TableStyle(style))
    return table


def _timeline(timeline: list[Entry], styles: dict[str, ParagraphStyle]) -> list[object]:
    """Stated key dates on one line, in date order. Dates the documents do not state are listed below it."""
    dated = [e for e in timeline if e.status == AnswerStatus.FOUND and e.date]
    missing = [e.label for e in timeline if not (e.status == AnswerStatus.FOUND and e.date)]
    if not dated:
        return [Paragraph("No key dates are stated in the documents.", styles["body"])]
    width, height = CONTENT_WIDTH, 44 * mm
    drawing = Drawing(width, height)
    line_y = height / 2
    step = (width - 30 * mm) / max(len(dated) - 1, 1)
    drawing.add(Line(15 * mm, line_y, width - 15 * mm, line_y, strokeColor=GRID, strokeWidth=2))
    for index, entry in enumerate(dated):
        x = 15 * mm + index * step
        is_submission = entry.question_id == "PT-D05"
        colour = RISK if is_submission else NAVY
        drawing.add(Circle(x, line_y, 4.2, fillColor=colour, strokeColor=colour, strokeWidth=1.4))
        label_y = line_y + 13 * mm if index % 2 == 0 else line_y - 17 * mm
        drawing.add(
            String(
                x, label_y + 6, entry.label, fontName=BOLD, fontSize=7.4, fillColor=INK, textAnchor="middle"
            )
        )
        drawing.add(
            String(
                x,
                label_y - 3,
                _date_label(entry.date),
                fontName=REGULAR,
                fontSize=7,
                fillColor=colour,
                textAnchor="middle",
            )
        )
    blocks: list[object] = [drawing]
    if missing:
        blocks.append(
            Paragraph("<b>Not stated in the documents:</b> " + _text(", ".join(missing)), styles["small"])
        )
    return blocks


def _table(
    headers: list[str], rows: list[list[object]], widths: list[float], styles: dict[str, ParagraphStyle]
) -> Table:
    header = [Paragraph(_text(h), styles["head"]) for h in headers]
    body = [header] + rows
    table = Table(body, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, GRID),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
    ]
    for index in range(1, len(body)):
        if index % 2 == 0:
            commands.append(("BACKGROUND", (0, index), (-1, index), ZEBRA))
    table.setStyle(TableStyle(commands))
    return table


def _entry_rows(entries: list[Entry], styles: dict[str, ParagraphStyle]) -> list[list[object]]:
    rows = []
    for entry in entries:
        rows.append(
            [
                Paragraph(_text(entry.label), styles["cell_bold"]),
                _value_cell(entry, styles),
                Paragraph(_text(entry.source), styles["small"]),
                _status_cell(entry, styles),
            ]
        )
    return rows


def _flags(flags: list[dict], styles: dict[str, ParagraphStyle]) -> list[object]:
    if not flags:
        return [
            Paragraph(
                "No risks, opportunities or missing facts were identified from the verified answers.",
                styles["body"],
            )
        ]
    chips = []
    for flag in flags:
        colour, tint, label = FLAG_STYLE.get(flag["type"], FLAG_STYLE["risk"])
        refs = ", ".join(flag.get("refs", []))
        text = (
            f'<font color="{colour.hexval().replace("0x", "#")}"><b>{label}</b></font>'
            f"&nbsp;&nbsp;{_text(flag['text'])}"
            + (f'<br/><font size="7" color="#667085">Refs: {escape(refs)}</font>' if refs else "")
        )
        chips.append((Paragraph(text, styles["chip"]), tint))
    rows: list[list[Paragraph]] = []
    tints: list[list[colors.Color]] = []
    for index in range(0, len(chips), 2):
        pair = chips[index : index + 2]
        if len(pair) == 1:  # keep the grid square: an empty cell fills the second column
            pair.append((Paragraph("", styles["chip"]), colors.white))
        rows.append([pair[0][0], pair[1][0]])
        tints.append([pair[0][1], pair[1][1]])
    table = Table(rows, colWidths=[CONTENT_WIDTH / 2 - 2 * mm] * 2, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("INNERGRID", (0, 0), (-1, -1), 4, colors.white),
    ]
    for row_index, row_tints in enumerate(tints):
        for col_index, tint in enumerate(row_tints):
            commands.append(("BACKGROUND", (col_index, row_index), (col_index, row_index), tint))
    table.setStyle(TableStyle(commands))
    return [table]


class _NumberedCanvas(pdf_canvas.Canvas):
    """Writes 'Page x of y' by holding each page until the total is known."""

    footer_text: str = ""

    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        super().__init__(*args, **kwargs)
        self._saved_pages: list[dict] = []

    def showPage(self) -> None:  # noqa: N802
        self._saved_pages.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total = len(self._saved_pages)
        for state in self._saved_pages:
            self.__dict__.update(state)
            self._footer(self._pageNumber, total)
            super().showPage()
        super().save()

    def _footer(self, page: int, total: int) -> None:
        self.saveState()
        self.setStrokeColor(GRID)
        self.setLineWidth(0.6)
        self.line(MARGIN, 14 * mm, A4[0] - MARGIN, 14 * mm)
        self.setFont(REGULAR, 7.2)
        self.setFillColor(MUTED)
        self.drawString(MARGIN, 9.5 * mm, self.footer_text)
        self.drawRightString(A4[0] - MARGIN, 9.5 * mm, f"Page {page} of {total}")
        self.restoreState()


def _header_band(view: SnapshotView, styles: dict[str, ParagraphStyle]) -> Table:
    meta = (
        f"Tender reference: {_text(view.tender_reference)}   |   "
        f"Issuing authority: {_text(view.issuing_authority)}"
        f"   |   Report date: {view.report_date:%d %b %Y}"
    )
    block = [
        Paragraph("MODULE 1  ·  PRE-TENDER SNAPSHOT", styles["kicker"]),
        Spacer(1, 4),
        Paragraph(_text(view.project_name), styles["title"]),
        Spacer(1, 6),
        Paragraph(meta, styles["meta"]),
        Spacer(1, 3),
        Paragraph(f"Question bank v{view.bank_version}", styles["meta"]),
    ]
    table = Table([[block]], colWidths=[CONTENT_WIDTH], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 14),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
                ("LINEBELOW", (0, 0), (-1, -1), 3, TEAL),
            ]
        )
    )
    return table


def render_snapshot_pdf(view: SnapshotView) -> bytes:
    styles = _styles()
    buffer = io.BytesIO()
    _NumberedCanvas.footer_text = (
        f"Kiaratech  ·  Arecon pre-tender snapshot  ·  Confidential  ·  "
        f"Generated {view.report_date:%d %b %Y}  ·  Composed by {view.composed_by}  ·  {view.model}"
    )
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=20 * mm,
        title=f"Pre-tender snapshot: {view.project_name}",
        author="Kiaratech",
        subject="Module 1 pre-tender analysis",
    )
    story: list[object] = [_header_band(view, styles), Spacer(1, 12)]

    story.append(Paragraph(_text(view.headline), styles["lead"]))
    story.append(Spacer(1, 3))
    story.append(Paragraph(_text(view.summary), styles["body"]))
    story.append(
        Paragraph(
            f"Completeness: {view.completeness_found} of {view.completeness_total} key facts stated.",
            styles["small"],
        )
    )
    story.append(Paragraph("Key figures", styles["h2"]))
    story.append(_kpi_tiles(view.figures, styles, view.indicators))
    story.append(Paragraph("Key dates", styles["h2"]))
    story.extend(_timeline(view.timeline, styles))

    story.append(Paragraph("Points to note", styles["h2"]))
    story.extend(_flags(view.flags, styles))

    if view.indicators:
        story.append(Paragraph("Calculated indicators", styles["h2"]))
        story.append(
            Paragraph(
                "  ·  ".join(f"<b>{_text(i.label)}:</b> {_text(i.value)}" for i in view.indicators),
                styles["body"],
            )
        )
        story.append(
            Paragraph(
                "Calculated by rule from the verified figures; not estimated by the model.", styles["small"]
            )
        )

    widths = [CONTENT_WIDTH * 0.24, CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.25, CONTENT_WIDTH * 0.13]
    headers = ["Item", "Stated in the documents", "Source", "Status"]
    for title, entries in (
        ("Project overview", view.overview),
        ("Commercial terms", view.commercial),
        ("Eligibility (as stated)", view.eligibility),
        ("Submission and contact", view.submission),
    ):
        story.append(
            KeepTogether(
                [
                    Paragraph(title, styles["h2"]),
                    _table(headers, _entry_rows(entries, styles), widths, styles),
                ]
            )
        )

    if view.sections:
        story.append(Paragraph("Section notes", styles["h2"]))
        for section in view.sections:
            story.append(
                Paragraph(f"<b>{_text(section['id'])}.</b> {_text(section['narrative'])}", styles["body"])
            )

    story.append(Spacer(1, 10))
    story.append(Paragraph(_text(view.disclaimer), styles["disclaimer"]))

    story.append(PageBreak())
    story.append(Paragraph("Sources and checks", styles["h2"]))
    story.append(
        Paragraph(
            "Every stated value cites the document and page it was found on. Values the documents do not "
            "state are shown as 'Not stated in documents'.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 4))
    source_rows = []
    for entry in view.sources:
        source_rows.append(
            [
                Paragraph(entry.question_id, styles["cell_bold"]),
                Paragraph(_text(entry.label), styles["cell"]),
                _value_cell(entry, styles),
                Paragraph(_text(entry.source), styles["small"]),
                _status_cell(entry, styles),
            ]
        )
    story.append(
        _table(
            ["ID", "Question", "Answer", "Source", "Status"],
            source_rows,
            [
                CONTENT_WIDTH * 0.10,
                CONTENT_WIDTH * 0.30,
                CONTENT_WIDTH * 0.32,
                CONTENT_WIDTH * 0.18,
                CONTENT_WIDTH * 0.10,
            ],
            styles,
        )
    )
    document.build(story, canvasmaker=_NumberedCanvas)
    return buffer.getvalue()
