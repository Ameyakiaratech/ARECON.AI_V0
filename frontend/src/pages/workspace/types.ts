/* API response and request types for the workspace.
   Derived from backend/app/api/schemas.py, backend/app/api/v1/*.py, backend/app/models/domain.py,
   backend/app/models/pretender.py and backend/app/services/pretender/snapshot.py.
   Timestamps are ISO 8601 strings. */

/* ---------- Shared ---------------------------------------------------------- */

export interface StoredFile {
  name: string;
  extension: string;
  size_bytes: number;
  sha256: string;
}

/* ---------- Tender analysis ------------------------------------------------- */

export type TenderStatus =
  | "queued"
  | "parsing"
  | "indexing"
  | "generating_questions"
  | "answering"
  | "summarising"
  | "review"
  | "approved"
  | "failed";

export interface Tender {
  id: string;
  name: string;
  status: TenderStatus;
  progress_message: string;
  error: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  question_bank_version: number | null;
  approved_by: string | null;
  approved_at: string | null;
  files: StoredFile[];
}

export type TenderAnswerStatus = "verified" | "not_found";

export interface TenderCitation {
  chunk_id: string;
  document_name: string;
  page: number;
  quote: string;
}

export interface CheckOutcome {
  name: "schema" | "citation" | "quote" | "values" | "conflicts";
  passed: boolean;
  reason: string;
}

/** One answer as the reviewer sees it (GET /tenders/{id}/answers). */
export interface ReviewAnswer {
  tender_id: string;
  question_id: string;
  question: string;
  domain: string;
  section: string;
  answer_type: string;
  source: string;
  status: TenderAnswerStatus;
  value: string | null;
  citations: TenderCitation[];
  checks: CheckOutcome[];
  attempts: number;
  flagged: boolean;
  flag_reason: string;
  excluded: boolean;
  reviewer_corrected: boolean;
  reviewed_by: string | null;
  reviewed_at: string | null;
}

/** PATCH /tenders/{id}/answers/{question_id} body. */
export interface AnswerReviewBody {
  confirmed?: boolean;
  excluded?: boolean;
}

export interface AnswerCorrectionBody {
  value: string;
  citations: { chunk_id: string; page: number; quote: string }[];
}

/* ---------- Pre-tender (Module 1) ------------------------------------------- */

export type ProjectStage = "pre_tender" | "tender" | "closed";

export type ProjectDecisionKind = "participate" | "not_participating" | "reopen";

export interface DecisionRecord {
  decision: ProjectDecisionKind;
  reason: string;
  decided_by: string;
  decided_at: string;
}

export interface Project {
  id: string;
  name: string;
  stage: ProjectStage;
  created_by: string;
  created_at: string;
  updated_at: string;
  files: StoredFile[];
  latest_run_id: string | null;
  decisions: DecisionRecord[];
}

export type RunStatus = "queued" | "running" | "done" | "failed";

export interface PreRun {
  id: string;
  status: RunStatus;
  progress_message: string;
  bank_version: number;
  created_by: string;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  error: string | null;
  llm_calls: number;
  document_names: string[];
  question_count: number;
  /** Pipeline stage, for example "parsing" or "answering". Unknown values are shown as waiting. */
  stage: string;
  /** Percent complete, 0 to 100. */
  progress: number;
}

export type PreAnswerStatus = "found" | "not_stated" | "conflicting";

export interface PreCitation {
  document: string;
  page: number;
  quote: string;
}

export interface PreCheckResult {
  name: string;
  passed: boolean;
  reason: string;
}

export interface PreAnswer {
  question_id: string;
  section: string;
  question: string;
  answer_type: string;
  status: PreAnswerStatus;
  value: string | null;
  normalised: Record<string, unknown> | null;
  citations: PreCitation[];
  changed_from: string | null;
  checks: PreCheckResult[];
}

export interface SnapshotEntry {
  question_id: string;
  label: string;
  value: string;
  source: string;
  status: PreAnswerStatus;
  /** ISO date (YYYY-MM-DD), present for timeline entries. */
  date: string | null;
}

export interface SnapshotIndicator {
  label: string;
  value: string;
  urgent: boolean;
}

/**
 * The backend types flags as dict[str, Any]. The UI reads type and text only.
 * The composer documents type as "risk" | "opportunity" | "missing"; any other value is shown as a risk.
 */
export interface SnapshotFlag {
  type: string;
  text: string;
  refs?: string[];
}

/** The snapshot view. Other backend fields (sections, sources, timeline and so on) are not used by the workspace. */
export interface Snapshot {
  headline: string;
  summary: string;
  figures: SnapshotEntry[];
  indicators: SnapshotIndicator[];
  flags: SnapshotFlag[];
  disclaimer: string;
}

/** GET /projects/{id}/pre-tender/analysis. The backend returns null (not 404) when no run exists. */
export interface ProjectAnalysis {
  run: PreRun;
  answers: PreAnswer[];
  snapshot: Snapshot | null;
}

/* ---------- Bid query (contractor pre-bid query) ---------------------------- */

export interface ContractorQueryItemBody {
  description: string;
  topic: string;
  reference: string;
  tender_text: string;
  query: string;
}

/** POST /bid-queries/contractor/workbook body. Returns an .xlsx file. */
export interface ContractorQueryRequestBody {
  project_name: string;
  client_name: string;
  work_name: string;
  vendor_name: string;
  queries: ContractorQueryItemBody[];
}
