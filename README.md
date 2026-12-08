# Arecon Tender Analysis (POC)

Secure, grounded LLM pipeline that turns uploaded tender documents into a tender analysis report.
Implements the architecture in `docs/reference/Arecon_Tender_Analysis_System_Design_1.pdf` (v1.0).

## Repository layout

```
backend/     FastAPI API, analysis worker, scripts, tests, data, Python config (pyproject.toml, uv.lock)
frontend/    React + TypeScript + Vite app: public website and workspace (built into frontend/web/, served by the API), Streamlit MVP (frontend/streamlit/)
docs/        Module documentation and reference material
```

All backend commands below run from the `backend` folder unless stated otherwise.

- **Language / framework:** Python 3.12, FastAPI, Pydantic v2
- **Database:** MongoDB Atlas (PyMongo async client)
- **Background jobs:** a MongoDB-backed job queue (`jobs` collection) run by worker processes
- **LLM:** any OpenAI-compatible endpoint (`/chat/completions`, `/embeddings`), e.g. apinex. Not configured yet.
- **Reports:** Jinja2 → WeasyPrint (PDF), python-docx (DOCX), matplotlib (charts)
- **UI:** Streamlit MVP (talks only to the API)

## Workflow

```
Upload ──► Gate 0 ──► Parse ──► Chunk + embed ──► Generate questions ──► Gate 1 ──► Answer ──► Gate 2
(API)     (type,size,  (PDF/DOCX/  (MongoDB)        (LLM, per domain,       (wording,   (redact,   (5 checks,
           magic,       XLSX,OCR)                    from locked bank        section,    LLM,       1 retry,
           malware)                                  patterns)              duplicate,  restore)   safe fail)
                                                                             answerable)
──► Section summaries ──► Gate 3 ──► Review (Gate 4) ──► Approve ──► Render PDF/DOCX
    (verified answers     (numbers,   (reviewer confirms  (locks;     (SHA-256 recorded,
     only)                 names)      flagged answers)   summaries    encrypted at rest)
                                                          revalidated)
```

Each stage only runs if the previous one passed. Failures set the tender to `failed` with a reason and an audit event.

### Question bank (one-off setup, admin)

1. `POST /api/v1/question-bank/versions` imports the question workbook (sheet `Questions`) as a **draft**.
2. `POST /api/v1/question-bank/versions/{v}/lock` runs the **LLM pattern analysis** (structure, wording patterns, domain keywords, style rules) and locks the version.
3. Expert suggestions go through `POST /api/v1/question-bank/suggestions` (Gate 1) and are approved into the next draft.

For each tender, the LLM uses the locked bank's pattern profile and the tender's most relevant excerpts to propose tender-specific questions. Each candidate must pass Gate 1. Accepted questions are answered like the bank questions and are marked **NEW** in the report. The reviewer can exclude any of them at Gate 4.

## Pre-tender analysis (Module 1)

Before a tender is bought, the user uploads the public pre-tender documents. The system answers 51 fixed
key-fact questions with cache-augmented generation (whole documents in context, one call per section),
checks every citation against the parsed pages, and produces a one-page Snapshot (PDF and JSON).
Tender analysis (Module 2) stays locked for the project until a *participate* decision is recorded.

- Routes: `/api/v1/projects/...` and `/api/v1/pre-tender/question-bank` (see the table in `docs/pretender-module.md`).
- Workspace: **Pre-tender** in the sidebar.
- Design, rules, configuration and deviations from the workflow document: `docs/pretender-module.md`.
- Layout rules for the DOCX tender report: `docs/report-layout-rules.md`.

## Security controls

| Control | Where |
|---|---|
| Read-only, least-privilege data access | `ReadOnlyTenderBroker` uses a separate read-only Atlas user (`MONGODB_BROKER_URI`); no write methods exist on that repository |
| Tender-scoped retrieval only | Chunk queries are filtered by `tender_id`; citations from other tenders fail the citation check |
| Minimise & redact | Top-k excerpts, character budget, masking of emails, phones, PAN and configured client names (`app/services/security/redactor.py`) |
| Prompt guard | Instruction-like text stripped; excerpts wrapped as quoted data (`prompt_guard.py`) |
| LLM has no tools or credentials | `LLMGateway` is the single exit; the model only returns JSON |
| Strict output contract | Pydantic `Answer` model; anything else fails the schema check |
| Grounding validator | Schema, citation, quote (≥90% fuzzy), values, corrigendum conflicts (`app/services/grounding/`) |
| Safe failure | One automatic retry, then `not_found` and flagged for the reviewer |
| Gate 3 | Numbers and names in summaries must appear in verified evidence; unsupported sentences are removed |
| Gate 0 | Extension allow-list, size limit, magic bytes, OOXML structure, ClamAV scan (fails closed when required) |
| Encryption at rest | Fernet (`FILE_ENCRYPTION_KEY`) for uploads and generated reports |
| Auth and RBAC | JWT (HS256), bcrypt passwords, roles `analyst`, `reviewer`, `admin`; analysts see only their own tenders |
| Rate limiting | Login endpoint (per client IP, in-process; use Redis-backed limits for multiple replicas) |
| Audit trail | Append-only collection written by the application; prompts, excerpt IDs, check results, reviewer actions |
| Secrets | Environment only (`.env` locally, Key Vault in production); the API key is never logged |

## Project layout

Paths below are relative to `backend/`.

```
app/
  main.py                 FastAPI app factory (uvicorn app.main:create_app --factory)
  container.py            Composition root (shared by API and worker)
  core/                   config, errors, JWT/password, logging, rate limiter
  db/                     MongoDB connections, indexes, repositories
  models/domain.py        Enums and persisted record models
  schemas/llm.py          LLM output contracts (Answer, pattern, generation, summary)
  schemas/review.py       Reviewer request body
  api/                    Dependencies, HTTP schemas, v1 routers
  services/
    ingestion/            Gate 0, malware scan, encrypted blob store, parsers, chunker
    ai/                   LLM gateway (OpenAI-compatible), prompt templates
    security/             Broker (read-only index), redactor, prompt guard, excerpts
    grounding/            Validator (5 checks), Gate 3 summary check, pure rules
    question_bank/        Importer, answer types, Gate 1, pattern analysis, generator, bank service
    answering.py          Grounded answering with one retry
    summaries.py          Section summaries from verified answers
    review.py             Gate 4: corrections, approval
    reporting/            Report model, charts, Jinja2 template, PDF/DOCX renderers
    pipeline.py           Per-tender orchestration with stage status
    tenders.py, auth.py, audit.py, jobs.py, evaluation.py
  workers/worker.py       Analysis worker (claims jobs from MongoDB)
scripts/                  seed_question_bank, create_user, evaluate
tests/                    Unit tests + end-to-end workflow test (in-memory repos, scripted LLM)
data/                     Question bank workbook used by the seed script and tests
```

## API (v1)

| Method | Path | Role |
|---|---|---|
| POST | `/api/v1/auth/login` | public (rate-limited) |
| POST | `/api/v1/auth/users` | admin |
| POST | `/api/v1/tenders` | analyst (multipart `files`, optional `name`; returns 202) |
| GET | `/api/v1/tenders` | any (analysts see own) |
| GET | `/api/v1/tenders/{id}` | any (analysts see own) |
| GET | `/api/v1/tenders/{id}/answers` | reviewer |
| GET | `/api/v1/tenders/{id}/summaries` | reviewer |
| PATCH | `/api/v1/tenders/{id}/answers/{qid}` | reviewer (correction, exclude, or confirm) |
| POST | `/api/v1/tenders/{id}/approve` | reviewer |
| POST | `/api/v1/tenders/{id}/report?format=pdf\|docx` | analyst or reviewer |
| GET | `/api/v1/tenders/{id}/audit` | admin (full audit trail) |
| GET/POST | `/api/v1/question-bank/versions` | admin |
| GET | `/api/v1/question-bank/versions/{v}` | admin |
| GET | `/api/v1/question-bank/versions/{v}/questions` | admin |
| POST | `/api/v1/question-bank/versions/{v}/lock` | admin |
| GET/POST | `/api/v1/question-bank/suggestions` | admin |
| POST | `/api/v1/question-bank/suggestions/{id}/approve` | admin |
| GET | `/health`, `/health/ready` | public |

Errors use one shape: `{"error": {"code": "...", "message": "...", "details": {...}}}`.

## Setup

Prerequisites: [uv](https://docs.astral.sh/uv/), a MongoDB Atlas cluster, and an LLM API key. Optional: ClamAV, Tesseract (for OCR), and the GTK runtime on Windows (for WeasyPrint PDF output).

```bash
cd backend
uv sync --group dev            # Python 3.12 from .python-version
cp .env.example .env           # then fill in the values (see below)
uv run pytest                  # unit + end-to-end workflow tests (no network needed)
uv run ruff check app scripts tests
```

Generate the file-encryption key once:

```bash
uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Create users, then seed the question bank:

```bash
uv run python -m scripts.create_user --username admin --role admin
uv run python -m scripts.seed_question_bank --file data/Tender_Report_Question_Dataset.xlsx --dry-run
uv run python -m scripts.seed_question_bank --file data/Tender_Report_Question_Dataset.xlsx --actor admin --lock
```

Run the services (three terminals, all from the `backend` folder):

```bash
uv run uvicorn app.main:create_app --factory --reload     # API on :8000, docs at /docs
uv run python -m app.workers.worker                      # analysis worker (run one or more)
uv run streamlit run ../frontend/streamlit/streamlit_app.py   # optional MVP UI
```

## Models and configuration

| Job | Provider | Setting |
|---|---|---|
| Chat: answers, question generation, summaries, pattern analysis | apinex (OpenAI-compatible) | `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` |
| Embeddings: chunks and questions | local Ollama, `nomic-embed-text:latest` | `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL` |

- Question generation adds `GENERATED_QUESTIONS_PER_DOMAIN` (default **50**) new questions per domain for each tender.
  That is about 400 extra questions, so each tender makes roughly 800 answer calls. `LLM_MAX_CALLS_PER_JOB` caps the spend per job.
- nomic-embed-text receives its `search_document:` / `search_query:` prefixes automatically.
- Login is JWT only (no SSO) for the POC.

## History and outputs

- **MongoDB Atlas** keeps tenders (status history, owner, files), question bank versions, every answer, summary, report record and the audit trail.
- **Uploaded files and reports** are encrypted (Fernet) and stored in MongoDB GridFS, so the history is in the database.
- **Output folder:** each tender gets `backend/output/<tender name>/` (a `_<id>` suffix is added if another tender already uses that name). Each render writes:
  - `report_vN.pdf` or `report_vN.docx`: the formatted report;
  - `analysis_vN.xlsx`: every question with status, answer, citation, checks, review history and flags, plus section summaries and attention items;
  - `analysis_vN.json`: the same analysis in machine-readable form.

## Evaluation

Create a gold CSV with columns `question_id,expected`, then:

```bash
uv run python -m scripts.evaluate --tender-id <id> --gold gold.csv
```

It reports accuracy, not-found rate and mismatches, following the field-level accuracy target in the PDF.

## Known limitations (POC)

- **Retrieval** is an in-process cosine index over one tender's chunks, loaded per job. Atlas Vector Search can replace it behind `TenderIndex` when tenders get large.
- **Tables in PDFs** are extracted as text, not structured tables (the PDF's pdfplumber/Camelot step is not implemented yet).
- **Masking** uses regex patterns, not Presidio. Recall is limited to the patterns listed above.
- **DOCX** is built with python-docx, not docxtpl templates.
- **Rate limiting** is in-process. Use Redis-backed limits for several API replicas.
- **Audit immutability** is enforced by the application only. Grant the application's Atlas user insert and find rights, with no update or delete, to make it real.
- **Monitoring and alerting** (PDF platform layer) are not wired; logs are JSON to stdout.
- **Cost:** each tender issues roughly one LLM call per question (about 400+ calls for the current bank), plus retries. `LLM_MAX_CALLS_PER_JOB` caps spend per job.
