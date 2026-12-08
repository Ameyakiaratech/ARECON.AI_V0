/* Pre-tender project (#/pretender/project/<id>): documents, analysis, snapshot, question register and decision.
   Refreshes every 4 seconds while an analysis run is queued or running. */
import { useCallback } from "react";
import { ErrorNotice, LoadingState } from "../shared/ui";
import { useInterval } from "../shared/useInterval";
import { useLoader } from "../shared/useLoader";
import type { Project, ProjectAnalysis } from "../types";
import { canChangeProject, useWorkspaceUser } from "../user";
import { fetchAnalysis, fetchProject } from "./pretenderApi";
import { StagePill } from "./pretenderLabels";
import { ProjectAnalysisSection } from "./ProjectAnalysis";
import { ProjectDecision } from "./ProjectDecision";
import { ProjectDocuments } from "./ProjectDocuments";
import { ProjectRegister } from "./ProjectRegister";
import { ProjectSnapshot } from "./ProjectSnapshot";

const POLL_MS = 4000;

interface ProjectPageData {
  project: Project;
  analysis: ProjectAnalysis | null;
}

interface PretenderProjectViewProps {
  projectId: string;
}

export function PretenderProjectView({ projectId }: PretenderProjectViewProps) {
  const user = useWorkspaceUser();
  const load = useCallback(async (): Promise<ProjectPageData> => {
    const project = await fetchProject(projectId);
    const analysis = await fetchAnalysis(projectId);
    return { project, analysis };
  }, [projectId]);
  const { state, reload } = useLoader(load);

  const run = state.status === "ready" ? state.data.analysis?.run ?? null : null;
  const busy = run !== null && (run.status === "queued" || run.status === "running");
  useInterval(reload, busy ? POLL_MS : null);

  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorNotice message={state.message} />;

  const { project, analysis } = state.data;
  const change = canChangeProject(user, project);

  return (
    <>
      <header className="app__head">
        <div>
          <a className="small muted" href="#/pretender">
            &larr; All pre-tender projects
          </a>
          <h1 style={{ marginTop: 10 }}>{project.name}</h1>
          <div className="row" style={{ marginTop: 10 }}>
            <StagePill stage={project.stage} />
          </div>
        </div>
      </header>
      <ProjectDocuments project={project} change={change} onChanged={reload} />
      <ProjectAnalysisSection project={project} run={run} change={change} busy={busy} onStarted={reload} />
      {analysis?.snapshot ? <ProjectSnapshot projectId={project.id} snapshot={analysis.snapshot} /> : null}
      {analysis && analysis.answers.length > 0 ? <ProjectRegister answers={analysis.answers} /> : null}
      <ProjectDecision project={project} run={run} change={change} onDecided={reload} />
    </>
  );
}
