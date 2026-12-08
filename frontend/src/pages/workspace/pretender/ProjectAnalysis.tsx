/* Section 2: the analysis run. Shows its status, progress while it runs, and the button that starts a run. */
import { useState } from "react";
import { formatDate } from "../../../shared/format";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import type { PreRun, Project } from "../types";
import { runPreTenderAnalysis } from "./pretenderApi";
import { ProjectProgress } from "./ProjectProgress";
import { RUN_LABEL } from "./pretenderLabels";

interface ProjectAnalysisSectionProps {
  project: Project;
  run: PreRun | null;
  change: boolean;
  busy: boolean;
  onStarted: () => void;
}

export function ProjectAnalysisSection({ project, run, change, busy, onStarted }: ProjectAnalysisSectionProps) {
  const statusText = run ? RUN_LABEL[run.status] : "Not run yet";
  const canRun = change && project.stage === "pre_tender" && project.files.length > 0 && !busy;

  return (
    <section className="panel">
      <div className="panel__head">
        <b>2. Analysis</b>
        <span className="small muted">{statusText}</span>
      </div>
      {run?.status === "failed" ? (
        <div className="notice notice--error" role="alert">
          {run.error || "The analysis failed."}
        </div>
      ) : null}
      {busy && run ? <ProjectProgress run={run} /> : null}
      {run?.status === "done" ? (
        <p className="small muted">
          {`Completed ${formatDate(run.finished_at)} · question bank v${run.bank_version} · ${run.llm_calls} model calls`}
        </p>
      ) : null}
      {canRun ? <RunButton projectId={project.id} label={run ? "Run again" : "Run pre-tender analysis"} onStarted={onStarted} /> : null}
    </section>
  );
}

function RunButton({ projectId, label, onStarted }: { projectId: string; label: string; onStarted: () => void }) {
  const [running, setRunning] = useState(false);

  async function handleRun(): Promise<void> {
    setRunning(true);
    try {
      await runPreTenderAnalysis(projectId);
      toast("Analysis queued. The snapshot appears here when it is ready.", "ok");
      onStarted();
    } catch (error) {
      toast(messageOf(error), "error");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="row" style={{ justifyContent: "flex-end" }}>
      <button className="btn btn--primary" id="runAnalysis" type="button" disabled={running} onClick={() => void handleRun()}>
        {label}
      </button>
    </div>
  );
}
