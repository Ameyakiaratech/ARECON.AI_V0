"""Report design tokens, taken from the reference 'Board-Level Executive Bid Decision Report'.

Every renderer (HTML/PDF, DOCX and charts) reads from here so the template stays consistent.
"""

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class Palette:
    navy: str = "#1F3864"  # headings, table headers, primary tiles
    navy_dark: str = "#1F3863"  # KPI tile base (reference uses this near-identical navy)
    gold: str = "#C9972F"  # section sub-headings, header rule, call-out accent
    gold_tint: str = "#FBF3E2"  # call-out background
    red: str = "#C00000"  # STRICTLY CONFIDENTIAL, not-found emphasis
    red_tint: str = "#FAEAEA"  # risk call-out background
    pink: str = "#E7A49F"  # HIGH risk cell fill
    amber: str = "#E8A23C"  # MEDIUM risk cell fill / amber tile
    orange: str = "#D98236"  # secondary tile
    ochre: str = "#C8962E"  # gold tile
    green_tint: str = "#C5DFB4"  # LOW risk cell fill (used for verified)
    text: str = "#222222"  # body text
    muted: str = "#666666"  # header/footer meta text
    grid: str = "#D8D9D8"  # table borders
    zebra: str = "#F1F2F1"  # alternate table rows
    label: str = "#F1F2F1"  # key/value label column
    panel: str = "#EDF0F7"  # light blue-grey panel


PALETTE = Palette()


class Status(StrEnum):
    VERIFIED = "verified"
    REVIEWED = "reviewed"  # corrected or confirmed by a reviewer
    NOT_FOUND = "not_found"
    EXCLUDED = "excluded"


STATUS_LABELS: dict[Status, str] = {
    Status.VERIFIED: "VERIFIED",
    Status.REVIEWED: "REVIEWED",
    Status.NOT_FOUND: "NOT FOUND",
    Status.EXCLUDED: "EXCLUDED",
}

# Same semantic colours as the reference: green = safe, amber = attention, pink = critical.
STATUS_FILL: dict[Status, str] = {
    Status.VERIFIED: PALETTE.green_tint,
    Status.REVIEWED: PALETTE.amber,
    Status.NOT_FOUND: PALETTE.pink,
    Status.EXCLUDED: PALETTE.grid,
}

FONT_STACK = "Calibri, Carlito, 'Segoe UI', Arial, sans-serif"
