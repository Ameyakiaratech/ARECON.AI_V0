/* File download helpers. The object URL is released after 4 seconds, as the legacy workspace did. */

const REVOKE_DELAY_MS = 4000;

/** Matches filename="..." with or without quotes. Used for report and snapshot downloads. */
export const LOOSE_FILENAME = /filename="?([^";]+)"?/;

/** Matches a quoted filename only. Used for the bid query workbook. */
export const QUOTED_FILENAME = /filename="([^"]+)"/;

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), REVOKE_DELAY_MS);
}

export function filenameFromDisposition(header: string | null, pattern: RegExp, fallback: string): string {
  const match = pattern.exec(header ?? "");
  return match ? match[1] : fallback;
}
