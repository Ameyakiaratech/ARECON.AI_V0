# Report layout rules (DOCX)

These rules define how the tender analysis report is laid out. They are implemented in:

- `app/services/reporting/layout.py` (block selection, numbering, title cleaning)
- `app/services/reporting/render.py` (DOCX structure and styling)
- `app/services/reporting/charts.py` (figures)
- `app/services/reporting/theme.py` (colours and status tokens)

If you change a rule, change the code and this file together, and update `tests/test_report_layout.py`.

Reference design: *Board-Level Executive Bid Decision Report* (cover, running header, numbered navy headings with gold rules, KPI tiles, navy tables with zebra rows, status colours, call-outs).

## R-01 Page and typography

| Item | Value |
|---|---|
| Page | US Letter, 21.59 x 27.94 cm |
| Margins | Left and right 1.9 cm (usable width 17.7 cm); top 2.6 cm; bottom 2.0 cm |
| Body text | Calibri 10 pt, line spacing 1.15, 6 pt after |
| Heading 1 | Calibri 15 pt bold, navy, gold rule underneath, starts a new page |
| Heading 2 | Calibri 11 pt bold, gold, 12 pt before |
| Table text | 8.5 pt; status labels 7 pt bold |
| Captions | 8 pt italic, muted, centred under each figure |
| Header | Tender name left, classification right (red, bold), gold rule. Not shown on the cover |
| Footer | "Page X of Y" centred, using PAGE and NUMPAGES fields with a visible placeholder |

## R-02 Numbering

- Top-level sections are numbered 1, 2, 3 ... in reading order. Sub-sections are numbered `N.1`, `N.2`, `N.3`.
- Fixed structure: 1 Executive dashboard, 2 Executive summary, 3..N register sections (one per question-bank section), then Items requiring attention, Methodology and controls, and Approval.
- Document control and Contents are unnumbered front matter.
- Numbers are assigned by the renderer only. Source text never supplies a number.

## R-03 Section titles

- Remove the leading number from each question-bank section name (for example `3. Bid / No-Bid Decision Matrix` becomes `Bid / No-Bid Decision Matrix`). See `clean_title`.
- Show the domain once per section, as the lead line under the heading.

## R-04 Choose content by what the section contains

Each register section is built from blocks, in this order:

| Block | Included when | Form |
|---|---|---|
| Lead line | Always | One muted line: domain, question count, answered and not-found counts |
| Key findings | The section has a verified summary | Bullets |
| Question register | Two or more questions | Table (see R-05) |
| Question and answer | Exactly one question | Paragraphs: bold question, answer, source line (see R-06) |
| Status profile | Four or more questions | Comparison chart (see R-07) |

There is **no** rule that every page must be a table. A section with one question must not produce a table, and a section with no summary must not get a Key findings block.

## R-05 Tables

- Navy header row with white bold text. The header row repeats on every page.
- Light horizontal rules only. No vertical rules.
- Zebra rows (alternate rows shaded) for registers with more than two rows.
- Rows never split across pages.
- Column widths are fixed and sum to 17.7 cm.
- Status cells use the fill from `STATUS_FILL` (verified: green, reviewed: amber, not found: pink).
- Not-found answers are shown in red italics.

## R-06 Paragraphs

- Use paragraphs for narrative content: findings, methodology, limits and single-question sections.
- Use bullets for lists of two or more statements. Do not use a table for a list of sentences.
- Keep a question with its answer (keep-with-next).

## R-07 Charts and diagrams

Each figure is numbered in order ("Figure 1: ...") and has a caption.

| Figure | Where | Chart type |
|---|---|---|
| Status mix | 1.2 Dashboard | Donut: verified, reviewed, not found |
| Coverage by section | 1.3 Dashboard | Stacked horizontal bars per section |
| Status profile | Register section, four or more questions | Bars: verified, reviewed, not found |
| Verification flow | Methodology 1 | Flowchart: eight steps in two rows, arrows show direction |

All charts are generated in code from the report model. The model never generates chart or layout code.

## R-08 Summary of block usage

| Page type | Blocks |
|---|---|
| Cover | Logo, classification, title, facts table (key/value) |
| Document control | Revision table, confidentiality call-out |
| Contents | Numbered table (No. / Section) |
| Dashboard | KPI tiles, donut, coverage bars, coverage table |
| Executive summary | Bullets (headline), bold section names with bullets (findings) |
| Register section | Lead line, optional bullets, table or Q&A paragraphs, optional status chart |
| Attention | Warning call-out, attention table |
| Methodology | Flowchart, bullets (controls), warning call-out (limits) |
| Approval | Sign-off table with tall signature cells |

## R-09 Call-outs

- Call-outs are one-cell tables with a coloured left bar.
- Gold for information. Red for warnings (reviewer focus, confidentiality, honest limit).

## Commands

```bash
# Run the layout tests
uv run pytest tests/test_report_layout.py -q

# Lint the reporting package
uv run ruff check app/services/reporting tests

# Regenerate a report: approve the tender, then call
#   POST /api/v1/tenders/{id}/report?format=docx   (analyst or reviewer)
# The file is written to output/<tender name>/report_vN.docx
```

## Checks before release

1. `uv run pytest tests/test_report_layout.py` passes.
2. Open a generated DOCX in Word, check the cover, header, footer page numbers, and that table headers repeat on a page break.
3. Compare against the reference report for layout, not content.
