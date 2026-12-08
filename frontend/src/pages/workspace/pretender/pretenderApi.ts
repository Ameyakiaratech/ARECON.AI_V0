/* API calls for pre-tender projects. Paths, methods and bodies match the legacy app.js. */
import { ApiError, request, requestRaw } from "../../../shared/api";
import { appendFiles } from "../shared/fileSelection";
import { filenameFromDisposition, LOOSE_FILENAME, saveBlob } from "../shared/download";
import type { PreRun, Project, ProjectAnalysis, ProjectDecisionKind } from "../types";

const enc = encodeURIComponent;

export function fetchProjects(): Promise<Project[]> {
  return request<Project[]>("/projects");
}

export function fetchProject(projectId: string): Promise<Project> {
  return request<Project>(`/projects/${enc(projectId)}`);
}

/** The analysis for a project, or null when no run exists yet (a 404 is treated the same way). */
export async function fetchAnalysis(projectId: string): Promise<ProjectAnalysis | null> {
  try {
    return await request<ProjectAnalysis | null>(`/projects/${enc(projectId)}/pre-tender/analysis`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

export function createProject(name: string): Promise<Project> {
  return request<Project>("/projects", { method: "POST", body: { name } });
}

export function uploadPreTenderDocuments(projectId: string, files: readonly File[]): Promise<Project> {
  const form = new FormData();
  appendFiles(form, files);
  return request<Project>(`/projects/${enc(projectId)}/pre-tender/documents`, { method: "POST", form });
}

/** Queues an analysis run (202 Accepted). The snapshot appears when the run is done. */
export function runPreTenderAnalysis(projectId: string): Promise<PreRun> {
  return request<PreRun>(`/projects/${enc(projectId)}/pre-tender/analysis`, { method: "POST" });
}

export function recordDecision(projectId: string, decision: ProjectDecisionKind, reason: string): Promise<Project> {
  return request<Project>(`/projects/${enc(projectId)}/decision`, { method: "POST", body: { decision, reason } });
}

/** Deletes a project. The server checks confirmName against the project name again. */
export function deleteProject(projectId: string, confirmName: string): Promise<unknown> {
  return request<unknown>(`/projects/${enc(projectId)}`, { method: "DELETE", body: { confirm_name: confirmName } });
}

export async function downloadSnapshot(projectId: string, format: "pdf" | "json"): Promise<void> {
  const response = await requestRaw(`/projects/${enc(projectId)}/pre-tender/report?format=${format}`);
  const filename = filenameFromDisposition(
    response.headers.get("Content-Disposition"),
    LOOSE_FILENAME,
    `pre_tender_snapshot.${format}`,
  );
  saveBlob(await response.blob(), filename);
}
