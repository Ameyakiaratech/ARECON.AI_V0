"""Layout rules for the DOCX report. Mirrors docs/report-layout-rules.md: change both together.

The rules decide what each part of the report looks like from its content. Nothing here is a
fixed "every page is a table" template.
"""

import re
from enum import StrEnum

# Heading numbers that are fixed by the report structure (see docs/report-layout-rules.md, R-03).
DASHBOARD_NUMBER = 1
SUMMARY_NUMBER = 2
FIRST_REGISTER_NUMBER = 3
# Approval comes after "Items requiring attention" and "Methodology and controls".
APPROVAL_NUMBER_OFFSET = 2

# A section gets a table only when it has more than one question; one question reads as a paragraph.
MIN_ROWS_FOR_TABLE = 2
# A status chart is only worth drawing when a section has enough questions to show a pattern.
MIN_ROWS_FOR_CHART = 4

# Usable width on US Letter with 1.9 cm side margins (R-01). Every table sums to this value.
USABLE_WIDTH_CM = 17.7
FIGURE_WIDTH_CM = 16.0

# Question-bank section names carry their own numbers ("3. Bid / No-Bid ..."). The report numbers
# sections itself, so those prefixes are removed (R-03).
_NUMBER_PREFIX = re.compile(r"^\s*\d+(?:\.\d+)*[.)]?\s+")


class Block(StrEnum):
    LEAD = "lead"  # one introductory paragraph
    KEY_FINDINGS = "key_findings"  # bullets from the verified section summary
    REGISTER_TABLE = "register_table"  # question register as a table
    REGISTER_PARAGRAPHS = "register_paragraphs"  # a single question as a question/answer paragraph
    STATUS_CHART = "status_chart"  # comparison chart of verified, reviewed and not found


def clean_title(raw: str) -> str:
    """Return the section name without its question-bank number, ready to be numbered by the report."""
    title = _NUMBER_PREFIX.sub("", raw, count=1).strip()
    return title or raw.strip()


def section_blocks(*, rows: int, has_findings: bool) -> list[Block]:
    """Blocks for one register section, in reading order (R-04 to R-07)."""
    blocks = [Block.LEAD]
    if has_findings:
        blocks.append(Block.KEY_FINDINGS)
    blocks.append(Block.REGISTER_TABLE if rows >= MIN_ROWS_FOR_TABLE else Block.REGISTER_PARAGRAPHS)
    if rows >= MIN_ROWS_FOR_CHART:
        blocks.append(Block.STATUS_CHART)
    return blocks


def subsection_titles(blocks: list[Block]) -> dict[Block, str]:
    """Sub-heading text for each block that has one. Numbering is added by the renderer (R-02)."""
    titles = {
        Block.KEY_FINDINGS: "Key findings",
        Block.REGISTER_TABLE: "Question register",
        Block.REGISTER_PARAGRAPHS: "Question and answer",
        Block.STATUS_CHART: "Status profile",
    }
    return {block: titles[block] for block in blocks if block in titles}
