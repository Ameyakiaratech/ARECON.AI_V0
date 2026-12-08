/* Upload file rules: PDF, DOCX and XLSX only. Unsupported files are reported one by one, then the list is capped. */
import { toast } from "../../../shared/toast";

export const ACCEPTED_EXTENSIONS = [".pdf", ".docx", ".xlsx"] as const;

export const ACCEPT_ATTRIBUTE = ACCEPTED_EXTENSIONS.join(",");

export function pickSupportedFiles(files: readonly File[], maxFiles: number): File[] {
  const supported = files.filter((file) => {
    const name = file.name.toLowerCase();
    const ok = ACCEPTED_EXTENSIONS.some((extension) => name.endsWith(extension));
    if (!ok) toast(`${file.name} is not a supported file type.`, "error");
    return ok;
  });
  return supported.slice(0, maxFiles);
}

export function formatMegabytes(sizeBytes: number): string {
  return (sizeBytes / 1024 / 1024).toFixed(2);
}

export function appendFiles(form: FormData, files: readonly File[]): void {
  files.forEach((file) => form.append("files", file, file.name));
}
