/* API calls for tender analysis. Paths, methods and bodies match the legacy app.js. */
import { request, requestRaw } from "../../../shared/api";
import { saveBlob, filenameFromDisposition, LOOSE_FILENAME } from "../shared/download";
import type {
  AnswerCorrectionBody,
  AnswerReviewBody,
  ReviewAnswer,
  Tender,
} from "../types";

const enc = encodeURIComponent;

export function fetchTenders(): Promise<Tender[]> {
  return request<Tender[]>("/tenders");
}

export function fetchTender(tenderId: string): Promise<Tender> {
  return request<Tender>(`/tenders/${enc(tenderId)}`);
}

/** Uploads a tender pack. The API answers 202 Accepted with the new tender. */
export function createTender(form: FormData): Promise<Tender> {
  return request<Tender>("/tenders", { method: "POST", form });
}

export function fetchAnswers(tenderId: string): Promise<ReviewAnswer[]> {
  return request<ReviewAnswer[]>(`/tenders/${enc(tenderId)}/answers`);
}

export function saveAnswerReview(tenderId: string, questionId: string, body: AnswerReviewBody): Promise<ReviewAnswer> {
  return request<ReviewAnswer>(`/tenders/${enc(tenderId)}/answers/${enc(questionId)}`, { method: "PATCH", body });
}

export function saveAnswerCorrection(
  tenderId: string,
  questionId: string,
  body: AnswerCorrectionBody,
): Promise<ReviewAnswer> {
  return request<ReviewAnswer>(`/tenders/${enc(tenderId)}/answers/${enc(questionId)}`, { method: "PATCH", body });
}

export function approveTender(tenderId: string): Promise<Tender> {
  return request<Tender>(`/tenders/${enc(tenderId)}/approve`, { method: "POST" });
}

/** Generates a report, downloads it and lets the server file a copy in the tender folder. */
export async function downloadTenderReport(tenderId: string, format: "pdf" | "docx"): Promise<void> {
  const response = await requestRaw(`/tenders/${enc(tenderId)}/report?format=${format}`, { method: "POST" });
  const filename = filenameFromDisposition(response.headers.get("Content-Disposition"), LOOSE_FILENAME, `report.${format}`);
  saveBlob(await response.blob(), filename);
}
