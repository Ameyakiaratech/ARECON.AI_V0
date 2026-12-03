"""Code-generated charts in the report palette. The LLM never produces chart or layout code."""

import io

from matplotlib.figure import Figure

from app.services.reporting.layout import clean_title
from app.services.reporting.model import Dashboard, ReportSection
from app.services.reporting.theme import PALETTE

FLOW_STEPS = [
    "Upload and\nGate 0 checks",
    "Parse and\nchunk text",
    "Index with\nembeddings",
    "Generate and\nGate 1 checks",
    "Grounded answers\n(Gate 2)",
    "Section summaries\n(Gate 3)",
    "Human review\n(Gate 4)",
    "Approve and\nrender report",
]


def _figure(width: float, height: float) -> Figure:
    # Figure() avoids pyplot's global state, so charts can be rendered from worker threads.
    return Figure(figsize=(width, height), dpi=170)


def _png(figure: Figure) -> bytes:
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=170, bbox_inches="tight")
    return buffer.getvalue()


def _style_axis(axis) -> None:
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color(PALETTE.grid)
    axis.tick_params(axis="x", labelsize=7.5, colors=PALETTE.muted)


def coverage_chart_png(sections: list[ReportSection]) -> bytes | None:
    """Horizontal stacked bars per section: verified, reviewed, not found."""
    if not sections:
        return None
    labels = [clean_title(s.name)[:48] for s in sections]
    verified = [s.answered - s.reviewed for s in sections]
    reviewed = [s.reviewed for s in sections]
    not_found = [s.not_found for s in sections]
    positions = list(range(len(sections)))
    figure = _figure(7.5, max(2.6, 0.38 * len(sections) + 1.1))
    axis = figure.add_subplot(111)
    axis.barh(positions, verified, color=PALETTE.navy, label="Verified")
    axis.barh(positions, reviewed, left=verified, color=PALETTE.gold, label="Reviewed")
    left_not_found = [v + r for v, r in zip(verified, reviewed, strict=True)]
    axis.barh(positions, not_found, left=left_not_found, color=PALETTE.red, label="Not found")
    axis.set_yticks(positions, labels, fontsize=7.5, color=PALETTE.text)
    axis.invert_yaxis()
    axis.set_xlabel("Questions", fontsize=8, color=PALETTE.muted)
    axis.legend(fontsize=7.5, loc="lower right", frameon=False)
    _style_axis(axis)
    figure.tight_layout()
    return _png(figure)


def status_donut_png(dashboard: Dashboard) -> bytes | None:
    """Share of verified, reviewed and not-found answers across the whole report."""
    total = dashboard.total_questions
    if total == 0:
        return None
    verified = dashboard.answered - dashboard.reviewed
    values = [verified, dashboard.reviewed, dashboard.not_found]
    colours = [PALETTE.navy, PALETTE.gold, PALETTE.red]
    labels = ["Verified", "Reviewed", "Not found"]
    figure = _figure(6.0, 2.8)
    axis = figure.add_subplot(111)
    has_values = sum(values) > 0
    wedges, _ = axis.pie(
        values if has_values else [1],
        colors=colours if has_values else [PALETTE.grid],
        startangle=90,
        counterclock=False,
        wedgeprops={"width": 0.38, "edgecolor": "white", "linewidth": 1.2},
    )
    axis.text(
        0,
        0,
        f"{dashboard.coverage_pct:.0f}%\nanswered",
        ha="center",
        va="center",
        fontsize=9,
        color=PALETTE.navy,
        fontweight="bold",
    )
    axis.legend(
        wedges,
        [f"{label}: {value}" for label, value in zip(labels, values, strict=True)],
        loc="center left",
        bbox_to_anchor=(1.0, 0.5),
        fontsize=8,
        frameon=False,
    )
    axis.set_aspect("equal")
    return _png(figure)


def section_status_png(section: ReportSection) -> bytes | None:
    """Comparison of verified, reviewed and not-found counts for one section."""
    if section.total == 0:
        return None
    verified = section.answered - section.reviewed
    categories = ["Verified", "Reviewed", "Not found"]
    values = [verified, section.reviewed, section.not_found]
    figure = _figure(7.5, 1.9)
    axis = figure.add_subplot(111)
    bars = axis.barh(categories, values, color=[PALETTE.navy, PALETTE.gold, PALETTE.red], height=0.55)
    axis.invert_yaxis()
    axis.set_xlim(0, max(values) * 1.18 or 1)
    axis.bar_label(bars, padding=4, fontsize=8, color=PALETTE.text)
    axis.set_xlabel("Questions", fontsize=8, color=PALETTE.muted)
    axis.tick_params(axis="y", labelsize=8, colors=PALETTE.text, length=0)
    _style_axis(axis)
    figure.tight_layout()
    return _png(figure)


def flow_diagram_png() -> bytes:
    """Verification flow shown in the methodology section: eight steps in two rows of four."""
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    figure = _figure(7.5, 3.3)
    axis = figure.add_subplot(111)
    axis.set_xlim(0, 4)
    axis.set_ylim(0, 2)
    axis.axis("off")
    box_w, box_h = 0.8, 0.62
    centres = []
    for index, label in enumerate(FLOW_STEPS):
        row, column = divmod(index, 4)
        x = column + 0.5
        y = 1.45 if row == 0 else 0.55
        if row == 1:
            x = 3.5 - column  # second row runs right to left, so the flow snakes without crossing
        centres.append((x, y))
        axis.add_patch(
            FancyBboxPatch(
                (x - box_w / 2, y - box_h / 2),
                box_w,
                box_h,
                boxstyle="round,pad=0.02,rounding_size=0.06",
                facecolor=PALETTE.panel,
                edgecolor=PALETTE.navy,
                linewidth=1,
            )
        )
        axis.text(
            x,
            y,
            f"{index + 1}. {label}",
            ha="center",
            va="center",
            fontsize=6.6,
            color=PALETTE.text,
            linespacing=1.15,
        )
    for (x1, y1), (x2, y2) in zip(centres, centres[1:], strict=False):
        if abs(y1 - y2) < 1e-6:
            start, end = (
                (x1 + (box_w / 2 if x2 > x1 else -box_w / 2), y1),
                (
                    x2 - (box_w / 2 if x2 > x1 else -box_w / 2),
                    y2,
                ),
            )
        else:
            start, end = (x1, y1 - box_h / 2), (x2, y2 + box_h / 2)
        axis.add_patch(
            FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=9, color=PALETTE.gold, linewidth=1)
        )
    return _png(figure)
