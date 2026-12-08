/* Contractor pre-bid query: field rules, validation, error paths and the request body.
   Rules match the legacy bid-query.js and the API (backend/app/schemas/bid_query.py). */
import type { ContractorQueryRequestBody } from "../types";

export const MAX_QUERIES = 100;

/** Control characters that cannot be written to the workbook. */
const CONTROL_CHARACTERS = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/;

export type DetailKey = "project_name" | "client_name" | "work_name" | "vendor_name";
export type QueryKey = "topic" | "description" | "reference" | "tender_text" | "query";

export interface FieldSpec {
  label: string;
  max: number;
  required: boolean;
  placeholder: string;
  textarea: boolean;
}

export const DETAIL_ORDER: readonly DetailKey[] = ["project_name", "client_name", "work_name", "vendor_name"];

export const DETAIL_SPECS: Record<DetailKey, FieldSpec> = {
  project_name: {
    label: "Project name",
    max: 200,
    required: true,
    placeholder: "for example, SVKM's Sheth MA School, Andheri",
    textarea: false,
  },
  client_name: {
    label: "Client",
    max: 200,
    required: true,
    placeholder: "for example, Shri Vile Parle Kelawani Mandal",
    textarea: false,
  },
  work_name: { label: "Work", max: 200, required: true, placeholder: "for example, Civil work", textarea: false },
  vendor_name: {
    label: "Your company (vendor)",
    max: 200,
    required: true,
    placeholder: "Company name as registered",
    textarea: false,
  },
};

export const QUERY_ORDER: readonly QueryKey[] = ["topic", "description", "reference", "tender_text", "query"];

export const QUERY_SPECS: Record<QueryKey, FieldSpec> = {
  topic: {
    label: "Topic",
    max: 200,
    required: true,
    placeholder: "for example, Similar work experience",
    textarea: false,
  },
  description: {
    label: "Description",
    max: 500,
    required: false,
    placeholder: "Item or section the query relates to",
    textarea: false,
  },
  reference: {
    label: "Reference document, page or clause",
    max: 300,
    required: false,
    placeholder: "for example, NIT clause 4.2, page 12",
    textarea: false,
  },
  tender_text: {
    label: "As per tender document",
    max: 1000,
    required: false,
    placeholder: "Quote the tender wording this query refers to",
    textarea: true,
  },
  query: {
    label: "Your query",
    max: 2000,
    required: true,
    placeholder: "State the query clearly and specifically",
    textarea: true,
  },
};

export type QueryDraft = Record<QueryKey, string>;

export interface BidQueryDraft {
  details: Record<DetailKey, string>;
  queries: QueryDraft[];
}

/** Error messages keyed by field path: "details.<key>", "queries.<index>.<key>" or "queries". */
export type FieldErrors = Record<string, string>;

/** The generated workbook, kept in memory until the user downloads it or starts again. */
export interface WorkbookFile {
  blob: Blob;
  filename: string;
  vendor: string;
  project: string;
  count: number;
}

export function newQueryDraft(): QueryDraft {
  return { description: "", topic: "", reference: "", tender_text: "", query: "" };
}

export function newDraft(): BidQueryDraft {
  return {
    details: { project_name: "", client_name: "", work_name: "", vendor_name: "" },
    queries: [newQueryDraft()],
  };
}

export function detailPath(key: DetailKey): string {
  return `details.${key}`;
}

export function queryPath(index: number, key: QueryKey): string {
  return `queries.${index}.${key}`;
}

/** The DOM id of a field. The legacy markup used the same ids, so labels and error text stay linked. */
export function fieldIdOf(path: string): string {
  return `bq-${path.replace(/\./g, "-")}`;
}

function checkValue(label: string, value: string, max: number, required: boolean): string {
  const text = value.trim();
  if (required && !text) return `${label} is required.`;
  if (text.length > max) return `${label} must be ${max} characters or fewer.`;
  if (CONTROL_CHARACTERS.test(text)) return `${label} contains characters that cannot be used.`;
  return "";
}

export function detailMessage(key: DetailKey, value: string): string {
  const spec = DETAIL_SPECS[key];
  return checkValue(spec.label, value, spec.max, spec.required);
}

export function queryMessage(index: number, key: QueryKey, value: string): string {
  const spec = QUERY_SPECS[key];
  const message = checkValue(spec.label, value, spec.max, spec.required);
  return message ? `Query ${index + 1}: ${message}` : "";
}

export function validateDraft(draft: BidQueryDraft): FieldErrors {
  const errors: FieldErrors = {};
  DETAIL_ORDER.forEach((key) => {
    const message = detailMessage(key, draft.details[key]);
    if (message) errors[detailPath(key)] = message;
  });
  if (draft.queries.length === 0) errors.queries = "Add at least one query.";
  if (draft.queries.length > MAX_QUERIES) errors.queries = `A form can hold at most ${MAX_QUERIES} queries.`;
  draft.queries.forEach((query, index) => {
    QUERY_ORDER.forEach((key) => {
      const message = queryMessage(index, key, query[key]);
      if (message) errors[queryPath(index, key)] = message;
    });
  });
  return errors;
}

/** Sort key for focus order: details first, then the queries list, then each query's fields in order. */
function orderOf(path: string): number {
  if (path.startsWith("details.")) return 0;
  if (path === "queries") return 1;
  const [, index, key] = path.split(".");
  return 2 + Number(index) * 10 + QUERY_ORDER.indexOf(key as QueryKey);
}

/** The path that should receive focus after a failed check, or null when there are no errors. */
export function firstErrorPath(errors: FieldErrors): string | null {
  const paths = Object.keys(errors).sort((a, b) => orderOf(a) - orderOf(b));
  return paths.length > 0 ? paths[0] : null;
}

export function toRequestBody(draft: BidQueryDraft): ContractorQueryRequestBody {
  return {
    project_name: draft.details.project_name.trim(),
    client_name: draft.details.client_name.trim(),
    work_name: draft.details.work_name.trim(),
    vendor_name: draft.details.vendor_name.trim(),
    queries: draft.queries.map((query) => ({
      description: query.description.trim(),
      topic: query.topic.trim(),
      reference: query.reference.trim(),
      tender_text: query.tender_text.trim(),
      query: query.query.trim(),
    })),
  };
}

/** Clears one field's error when its new value is valid. Other errors wait for the next check. */
export function afterChange(errors: FieldErrors, path: string, message: string): FieldErrors {
  if (!errors[path] || message) return errors;
  return withoutKeys(errors, (key) => key !== path);
}

/** Sets or clears one field's error after it loses focus. */
export function afterBlur(errors: FieldErrors, path: string, message: string): FieldErrors {
  if (message) return { ...errors, [path]: message };
  return withoutKeys(errors, (key) => key !== path);
}

/** Removes the errors of every query. Used when a query is removed, because the indexes shift. */
export function withoutQueryErrors(errors: FieldErrors): FieldErrors {
  return withoutKeys(errors, (key) => !(key === "queries" || key.startsWith("queries.")));
}

function withoutKeys(errors: FieldErrors, keep: (key: string) => boolean): FieldErrors {
  return Object.fromEntries(Object.entries(errors).filter(([key]) => keep(key)));
}
