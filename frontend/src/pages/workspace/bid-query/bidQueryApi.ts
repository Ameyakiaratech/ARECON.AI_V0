/* API call for the contractor pre-bid query workbook. The response is an .xlsx file, not JSON. */
import { requestRaw } from "../../../shared/api";
import { filenameFromDisposition, QUOTED_FILENAME } from "../shared/download";
import type { ContractorQueryRequestBody } from "../types";

const FALLBACK_FILENAME = "PRE-BID QUERIES.xlsx";

export function requestWorkbook(body: ContractorQueryRequestBody): Promise<Response> {
  return requestRaw("/bid-queries/contractor/workbook", { method: "POST", body });
}

export function workbookFilename(response: Response): string {
  return filenameFromDisposition(response.headers.get("Content-Disposition"), QUOTED_FILENAME, FALLBACK_FILENAME);
}
