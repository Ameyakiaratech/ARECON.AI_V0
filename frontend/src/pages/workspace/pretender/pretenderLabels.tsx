/* Labels, pills, progress stages and date formatting for pre-tender projects (legacy STAGE_LABEL, RUN_LABEL, PRE_STAGES). */
import type { PreAnswerStatus, ProjectStage, RunStatus } from "../types";

const STAGE_LABEL: Record<ProjectStage, { text: string; pillClass: string }> = {
  pre_tender: { text: "Pre-tender analysis", pillClass: "pill--progress" },
  tender: { text: "Participating", pillClass: "pill--verified" },
  closed: { text: "Not participating", pillClass: "pill--neutral" },
};

export const RUN_LABEL: Record<RunStatus, string> = {
  queued: "Queued",
  running: "Running",
  done: "Ready",
  failed: "Failed",
};

/** The pipeline stages shown while a pre-tender run is in progress. */
export const PRE_STAGES: readonly { stage: string; label: string }[] = [
  { stage: "parsing", label: "Reading documents" },
  { stage: "indexing", label: "Indexing passages" },
  { stage: "answering", label: "Answering questions" },
  { stage: "composing", label: "Writing the summary" },
  { stage: "rendering", label: "Preparing the PDF" },
  { stage: "done", label: "Complete" },
];

export function StagePill({ stage }: { stage: ProjectStage }) {
  const label = STAGE_LABEL[stage];
  return <span className={`pill ${label.pillClass}`}>{label.text}</span>;
}

export function FactPill({ status }: { status: PreAnswerStatus }) {
  if (status === "found") return <span className="pill pill--verified">Found</span>;
  if (status === "conflicting") return <span className="pill pill--reviewed">Conflicting</span>;
  return <span className="pill pill--neutral">Not stated</span>;
}

/** Formats a calendar date (YYYY-MM-DD) in en-GB. Returns the input when it cannot be parsed. */
export function formatDateOnly(isoDate: string): string {
  const date = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(date.getTime())) return isoDate;
  return date.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}
