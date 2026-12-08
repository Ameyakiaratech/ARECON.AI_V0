/* Labels, pills and progress stages for tender analysis (legacy LABELS, STATUS_PILL and STAGES). */
import type { TenderStatus } from "../types";

export const STATUS_LABELS: Record<TenderStatus, string> = {
  queued: "Queued",
  parsing: "Parsing",
  indexing: "Indexing",
  generating_questions: "Generating questions",
  answering: "Answering",
  summarising: "Writing summaries",
  review: "Ready for review",
  approved: "Approved",
  failed: "Failed",
};

const STATUS_PILL_CLASS: Partial<Record<TenderStatus, string>> = {
  review: "pill--reviewed",
  approved: "pill--verified",
  failed: "pill--not_found",
};

/** The progress stages shown on the tender detail page, in order. */
export const TENDER_STAGES: readonly { status: TenderStatus; label: string }[] = [
  { status: "queued", label: "Queued" },
  { status: "parsing", label: "Parsing" },
  { status: "indexing", label: "Indexing" },
  { status: "generating_questions", label: "Questions" },
  { status: "answering", label: "Answering" },
  { status: "summarising", label: "Summaries" },
  { status: "review", label: "Ready for review" },
];

export function StatusPill({ status }: { status: TenderStatus }) {
  return <span className={`pill ${STATUS_PILL_CLASS[status] ?? "pill--progress"}`}>{STATUS_LABELS[status]}</span>;
}

/** Tenders that have finished their pipeline and are no longer polled. */
export function isTenderInProgress(status: TenderStatus): boolean {
  return status !== "review" && status !== "approved" && status !== "failed";
}
