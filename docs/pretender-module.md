# Module 1: Pre-Tender Analysis

Source: *Arecon Pre-Tender Analysis: Workflow and System Design* (v1.1, 14 October 2026).

Module 1 screens a tender opportunity before the user buys it. The user uploads the public pre-tender
documents; the system answers a fixed set of 51 key-fact questions and produces a one-page Snapshot
(PDF and JSON). Module 2 (the existing Tender Analysis) stays locked for a project until the user records a
*participate* decision.

## 1. Design principle: code finds and extracts, the model only writes

| Step | Done by | Model used |
|---|---|---|
| Split pages into sentences and chunks | Code | None |
| Rank passages for each question by meaning | Semantic search (RAG) | `nomic-embed-text` (Ollama) |
| Decide which passages may answer a question | Code: fixed phrase rules | None |
| Take the value from the passage | Code: typed span or sentence | None |
| Check the value against the page text | Code: exact match | None |
| Combine documents (corrigendum, conflict) | Code | None |
| Write the report narrative | Ollama, checked | `arecon-pretender` (qwen2.5:3b, larger context) |
| Layout, tables, PDF | Code (ReportLab) | None |

No generative model chooses or changes any value in the answers, so no answer can be invented by the model.

## 2. Workflow

```
Project created ─► Upload pre-tender docs (Gate 0) ─► Run analysis (worker)
                                                         │
   Parse pages ─► Sentences + chunks ─► Embed chunks once (nomic) ─► Embed the 51 questions
                                                         │
   For each question: eligible sentences (phrase rules) ─► typed value taken verbatim
                      ─► rank by similarity ─► verify against page ─► merge across documents
                                                         │
   Indicators (rules) ─► Narrative composed by Ollama (checked) ─► PDF + JSON
                                                         │
   Decision: participate ─► stage "tender" ─► Module 2 accepts a tender with this project_id
             not participating ─► stage "closed" ─► reopen returns to "pre_tender"
```

Stages: `pre_tender` → `tender` (participate) or `closed` (not participating) → `pre_tender` (reopen).

## 3. Code map

| Concern | Location |
|---|---|
| Domain models | `app/models/pretender.py` |
| Question bank v1 (51 questions, exact wording) | `app/services/pretender/question_bank.py` |
| Phrase rules per question | `app/services/pretender/rules.py` |
| Sentences, chunks, nomic ranking | `app/services/pretender/index.py` |
| Typed value extraction and candidate selection | `app/services/pretender/extractor.py` |
| Verbatim verification | `app/services/pretender/fact_check.py` |
| Merge across documents | `app/services/pretender/outcomes.py` |
| Normalisation and indicators (rules) | `app/services/pretender/normalise.py` |
| Narrative composition with checks and template fallback | `app/services/pretender/composer.py` |
| Snapshot view model (PDF and JSON) | `app/services/pretender/snapshot.py` |
| Snapshot PDF (ReportLab) | `app/services/pretender/pdf.py` |
| Application service and run | `app/services/pretender/service.py` |
| Repositories | `app/db/pretender_repositories.py` |
| Routes and schemas | `app/api/v1/pre_tender.py`, `app/schemas/pretender.py` |
| Module 2 gate (`project_id` on `POST /tenders`) | `app/services/tenders.py`, `app/api/v1/tenders.py` |
| Worker dispatch (`pretender:<run id>` jobs) | `app/workers/worker.py` |
| Workspace UI | `frontend/web/assets/js/app.js`, `frontend/web/app.html` |
| Tests | `backend/tests/test_pretender.py`, `backend/tests/test_pretender_api.py`, `backend/tests/fakes_pretender.py` |

## 4. Routes

All routes sit under `/api/v1` and use the existing JWT login and roles.

| Method | Path | Role | Notes |
|---|---|---|---|
| POST | `/projects` | analyst, admin | Creates a project (`201`) |
| GET | `/projects` | any | Analysts see their own projects |
| GET | `/projects/{id}` | owner, reviewer, admin | `403` for other analysts |
| DELETE | `/projects/{id}` | owner, admin | Body `{confirm_name}` must equal the project name exactly (`422` otherwise); `409` while a run is queued or running; removes the project, runs, answers, reports, stored files and output folder |
| POST | `/projects/{id}/pre-tender/documents` | owner, admin | Multipart `files`; Gate 0; only in `pre_tender` |
| POST | `/projects/{id}/pre-tender/analysis` | owner, admin | `202`; `409` if a run is active; `422` without documents |
| GET | `/projects/{id}/pre-tender/analysis` | view rights | Latest run (with `stage` and `progress` 0 to 100), answers and snapshot; `null` if none |
| GET | `/projects/{id}/pre-tender/report?format=pdf\|json` | view rights | `404` until a run is done |
| POST | `/projects/{id}/decision` | owner, admin | `participate` needs a finished run; body `{decision, reason}` |
| GET | `/pre-tender/question-bank` | admin | Active question bank |
| POST | `/pre-tender/question-bank` | admin | Publishes a new version (validated; earlier versions kept) |
| POST | `/tenders` (form `project_id`) | analyst, admin | `409` until the project is in stage `tender`; without `project_id` the existing flow is unchanged |

## 5. Extraction rules

**Eligibility.** A sentence can answer a question when it contains one of the question's phrases in
`rules.py`, or, for text answers only, when nomic-embed-text finds its meaning close to the question
(similarity at least 0.75, and at least 0.04 above the next-best sentence). Typed values (amounts, dates,
durations, areas, numbers) always need their phrase, because meaning alone cannot tell which number belongs
to which label.

**Typed questions** (money, date, percentage, duration, area, number). The value is the exact span of that
type inside the sentence, for example `Rs. 12,50,00,000/-` or `18 November 2026, 15:00 hrs`. If the type is
not in the sentence, the question is *not stated*.

**Composite and text questions** (for example "Money + text", "Text", "List", "Yes/No"). The value is the
whole sentence, in the document's own words, capped at 300 characters.

**Ranking.** Among eligible sentences in a document, the best one is chosen by the number of matching
phrases plus the nomic similarity between the question and the chunk containing the sentence. If the
embedding model is down, ranking falls back to phrases only and the run continues.

**Verification.** Every value must be an exact substring of its sentence, and every sentence an exact
substring of its page. Anything else is refused and the question is shown as *not stated*.

**Across documents.** Each document contributes one candidate. One distinct value: found. A corrigendum or
addendum disagreeing: the latest such document wins and the earlier value is shown as changed. Any other
disagreement: *conflicting*, with every value and source shown.

**Composition checks** (the narrative only). Refused if it contains bid or participation advice, a number not
in the verified data, or a reference to an unknown question. One retry, then template text.

**Indicators** (rules): days to bid deadline (flagged within `PRETENDER_URGENT_DAYS`), EMD as % of cost,
cost per sq m, completion months, completeness.

## 6. Configuration

| Setting (`.env`) | Default | Purpose |
|---|---|---|
| `PRETENDER_LLM_MODEL` | unset (uses `LLM_MODEL`) | Model for the report narrative only |
| `PRETENDER_MAX_DOCUMENTS` | 10 | Documents per project |
| `PRETENDER_URGENT_DAYS` | 7 | Bid deadline flag threshold (open decision for Arecon) |
| `EMBEDDING_MODEL` / `EMBEDDING_BASE_URL` | `nomic-embed-text` on Ollama | Passage ranking |

### Narrative model (Ollama)

Ollama's default context is short (about 2048 tokens on the installed version). The narrative prompt is
small, but the variant below keeps headroom:

```bash
# Modelfile
FROM qwen2.5:3b
PARAMETER num_ctx 8192
PARAMETER temperature 0
```

```bash
ollama create arecon-pretender -f Modelfile
```

Then set `PRETENDER_LLM_MODEL=arecon-pretender` in `.env`.

## 7. Snapshot PDF

- Built with ReportLab (no GTK needed). WeasyPrint is not used because it cannot load its native libraries
  on Windows.
- Pages: cover band with tender details; key figures (six tiles with source page); key dates line (stated
  dates only, with the others listed); points to note; calculated indicators; overview, commercial,
  eligibility and submission tables with short labels; section notes; disclaimer; then a sources table with
  every question, answer, citation and status.
- Footer on each page: confidentiality, generation date, who composed the text, model and page number.
- Stored encrypted in the vault and written to `output/<project>/pre_tender/snapshot_vN.pdf` with
  `analysis_vN.json`.

## 8. Deviations from the workflow document

| Document | Implementation | Reason |
|---|---|---|
| Model-based answering with page citations | Rule-based extraction, verbatim only; the model is not used for answers | Reduce hallucination; faster; repeatable |
| Redis question-bank cache | In-process cache keyed by version; the active version is checked on each job | No Redis (decision) |
| "CAG" (whole document in model context) | Document prepared once as a passage index, questions cached in memory; retrieval by nomic | Small local model and no hallucination guarantee; the design is RAG with a cached question bank |
| PostgreSQL tables | MongoDB collections `pretender_*` | Existing platform database |
| Celery / ARQ queue | Existing MongoDB `jobs` queue, job id `pretender:<run id>` | Existing queue |
| WeasyPrint PDF | ReportLab PDF | WeasyPrint needs GTK, unavailable on this machine |
| SharePoint saving | Vault copy and output folder | Not part of this platform |
| Subscriptions, Teams plans, account creation | Not implemented | Outside this module |
| JPG/PNG scanned notices | Not accepted (PDF, DOCX, XLSX only) | No image OCR in the platform yet |
| `decided` stage | Decision moves the project straight to `tender` or `closed` | Simpler state; the same gate |

## 9. Known limits

- **Recall depends on phrase rules.** An answer phrased with none of the question's phrases is *not stated*.
  The rules need checking against real notices.
- **Free-text answers are sentences, not summaries.** The reviewer sees the document's own wording and page.
- **Wrong sentence risk.** A broad phrase can match an unrelated sentence. Every value is verbatim with its
  page, so a reviewer can see and reject it; tighter phrases reduce this.
- **Accuracy is not yet measured.** Measure against a gold set of real notices before relying on results.

## 10. Validation

```bash
uv run pytest tests/test_pretender.py tests/test_pretender_api.py -q
uv run pytest -q
uv run ruff check app tests scripts   # run from the backend folder
```

The tests cover the phrase rules (all 51 questions), sentence splitting, page-bounded chunks, typed and
composite extraction, verbatim verification, corrigendum and conflict merge, the embedding fallback,
composition refusals, the full run, the stage gate in both directions, access rules, question-bank
publishing and HTTP status codes.

## 11. Open decisions (from the workflow document)

- Final question list and mandatory fields for the Snapshot.
- Urgency threshold for the bid deadline (`PRETENDER_URGENT_DAYS`).
- Eligibility self-check against the user's company profile.
- Languages other than English.
- Snapshot format: PDF only, or PDF with an on-screen dashboard.
- Arecon branding for the Snapshot template (currently the Kiaratech footer and palette).


## 12. Semantic matching and OCR (current)

**Semantic matching.** Every sentence and every question is embedded once per run with nomic-embed-text.
Questions are embedded in their own words. Matching uses the meaning of each sentence, with the rules above.

**Scanned documents (OCR).** Pages with no text layer are rendered at 300 dpi and read with RapidOCR (runs
locally, no system install). Split month names are repaired ("Nove mber" to "November"). Unreadable scans are
refused with a message asking for a clearer copy. Digital pages keep their text layer and are not OCR'd.
Every answer taken from a scanned page carries an `ocr` check, so it must be confirmed against the scan.

**Validation results (fictional notices, measured by `scripts/evaluate_pretender.py`):**

| Notice | Correct | Wrong | Missed | False positives |
|---|---|---|---|---|
| Original sample (DOCX) | 29 of 29 | 0 | 0 | 0 |
| Paraphrased notice (DOCX) | 25 of 26 | 0 | 1 | 0 |
| Paraphrased notice, scanned (PDF image, 300 dpi) | 21 of 26 | 0 | 5 | 0 |

These notices were written to test the rules and the OCR. The rule phrases were adjusted after looking at them,
so these results are optimistic. Accuracy on real tender notices is still unknown and must be measured with
real notices and correct answers (see below).

**Measuring real notices:**

```bash
uv run python -m scripts.evaluate_pretender --gold gold.json NIT.pdf
```

`gold.json` maps question IDs to the correct answer text, or to `"not_stated"`. The script reports correct,
wrong, missed and false-positive counts, and the time taken.

**Known limits:**
- Scanned notices can lose digits or spaces in OCR. The `ocr` check flags these, but the report does not yet show it.
- A phrase that no rule covers, and a text answer that no sentence matches clearly, is shown as not stated.
- The narrative in the report still falls back to template text when the model's wording is rejected.

## 13. Progress and deletion

- **Progress.** Each run records `stage` (`queued`, `parsing`, `indexing`, `answering`, `composing`, `rendering`, `done`) and `progress` (percent, 5, 15, 40, 70, 90, 100). The project page polls while a run is queued or running and shows the stages with a percentage bar.
- **Documents are asked for once.** The upload dropzone on the analysis section is hidden once the project has documents. Documents uploaded at project creation are not requested again.
- **Deletion.** The projects list shows Delete to the owner and admins. The dialog enables the button only when the typed name equals the project name exactly. The server checks the name again. Deletion removes the project document, its runs, answers and reports from MongoDB, the stored files from GridFS, the queued jobs and the `pre_tender` output folder. It is audited as `pretender.project_deleted`.

