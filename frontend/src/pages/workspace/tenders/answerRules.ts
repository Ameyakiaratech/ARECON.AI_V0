/* Review rules for tender answers: what counts as awaiting review, the status filters and the text search. */
import type { ReviewAnswer } from "../types";

export type AnswerFilter = "all" | "flag" | "verified" | "not_found" | "reviewed";

export const ANSWER_FILTERS: readonly { value: AnswerFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "flag", label: "Needs review" },
  { value: "verified", label: "Verified" },
  { value: "not_found", label: "Not found" },
  { value: "reviewed", label: "Reviewed" },
];

/** Flagged answers that have not been reviewed and are not excluded. Approval waits for these. */
export function isAwaitingReview(answer: ReviewAnswer): boolean {
  return answer.flagged && !answer.excluded && !answer.reviewed_at;
}

export function countAwaitingReview(answers: readonly ReviewAnswer[]): number {
  return answers.filter(isAwaitingReview).length;
}

export function isReviewed(answer: ReviewAnswer): boolean {
  return answer.reviewer_corrected || (answer.flagged && answer.reviewed_at !== null);
}

export function matchesFilter(answer: ReviewAnswer, filter: AnswerFilter): boolean {
  switch (filter) {
    case "all":
      return true;
    case "flag":
      return isAwaitingReview(answer);
    case "verified":
      return answer.status === "verified";
    case "not_found":
      return answer.status === "not_found";
    case "reviewed":
      return isReviewed(answer);
  }
}

export function matchesText(answer: ReviewAnswer, text: string): boolean {
  const needle = text.trim().toLowerCase();
  if (!needle) return true;
  return `${answer.question} ${answer.question_id} ${answer.value ?? ""}`.toLowerCase().includes(needle);
}
