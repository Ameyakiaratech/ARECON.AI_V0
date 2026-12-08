/* Section 5: the participate decision. The decision to participate stays with the user; it is recorded here.
   The buttons are shown only when the stage and the run allow them. */
import { useState } from "react";
import { formatDate } from "../../../shared/format";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import type { PreRun, Project, ProjectDecisionKind } from "../types";
import { recordDecision } from "./pretenderApi";

const CONFIRMATIONS: Partial<Record<ProjectDecisionKind, string>> = {
  participate: "Record that you will participate? This unlocks tender analysis.",
  not_participating: "Record that you will not participate?",
};

interface ProjectDecisionProps {
  project: Project;
  run: PreRun | null;
  change: boolean;
  onDecided: () => void;
}

export function ProjectDecision({ project, run, change, onDecided }: ProjectDecisionProps) {
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const canDecide = change && project.stage === "pre_tender" && run?.status === "done";

  async function handleDecision(decision: ProjectDecisionKind): Promise<void> {
    if (saving) return;
    const confirmation = CONFIRMATIONS[decision];
    if (confirmation && !window.confirm(confirmation)) return;
    setSaving(true);
    try {
      // The reason is sent only from the reason field; reopening has no field, so it sends an empty reason.
      await recordDecision(project.id, decision, canDecide ? reason.trim() : "");
      toast("Decision recorded.", "ok");
      setReason("");
      onDecided();
    } catch (error) {
      toast(messageOf(error), "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="panel">
      <div className="panel__head">
        <b>5. Decision</b>
      </div>
      <DecisionBody
        project={project}
        canChange={change}
        canDecide={canDecide}
        reason={reason}
        saving={saving}
        onReasonChange={setReason}
        onDecision={(decision) => void handleDecision(decision)}
      />
      {project.decisions.length > 0 ? (
        <table className="table" style={{ marginTop: 14 }}>
          <tbody>
            {project.decisions.map((record, index) => (
              <tr key={`${index}-${record.decided_at}`}>
                <td>{record.decision.replace(/_/g, " ")}</td>
                <td className="small muted">{record.decided_by}</td>
                <td className="small muted">{formatDate(record.decided_at)}</td>
                <td className="small">{record.reason || ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
    </section>
  );
}

interface DecisionBodyProps {
  project: Project;
  canChange: boolean;
  canDecide: boolean;
  reason: string;
  saving: boolean;
  onReasonChange: (value: string) => void;
  onDecision: (decision: ProjectDecisionKind) => void;
}

function DecisionBody({ project, canChange, canDecide, reason, saving, onReasonChange, onDecision }: DecisionBodyProps) {
  if (project.stage === "tender") {
    return (
      <>
        <div className="notice notice--ok">You chose to participate. Tender analysis is unlocked for this project.</div>
        <div className="row" style={{ marginTop: 14 }}>
          <a className="btn btn--primary" href={`#/new?project=${encodeURIComponent(project.id)}`}>
            Upload the tender documents
          </a>
        </div>
      </>
    );
  }
  if (project.stage === "closed") {
    return (
      <>
        <div className="notice notice--info">You chose not to participate. The snapshot stays available.</div>
        {canChange ? (
          <div className="row" style={{ marginTop: 14 }}>
            <button className="btn btn--ghost" type="button" disabled={saving} onClick={() => onDecision("reopen")}>
              Reopen project
            </button>
          </div>
        ) : null}
      </>
    );
  }
  if (canDecide) {
    return (
      <>
        <p className="small muted">
          Read the snapshot, then record your decision. The decision to participate stays with you.
        </p>
        <div className="field" style={{ marginTop: 12 }}>
          <label htmlFor="decisionReason">Reason (optional)</label>
          <input
            className="input"
            id="decisionReason"
            maxLength={500}
            placeholder="for example, scope fits our capability"
            value={reason}
            onChange={(event) => onReasonChange(event.target.value)}
          />
        </div>
        <div className="row" style={{ justifyContent: "flex-end", gap: 10 }}>
          <button className="btn btn--ghost" type="button" disabled={saving} onClick={() => onDecision("not_participating")}>
            Not participating
          </button>
          <button className="btn btn--primary" type="button" disabled={saving} onClick={() => onDecision("participate")}>
            Participate
          </button>
        </div>
      </>
    );
  }
  return <p className="small muted">The decision opens when the snapshot is ready.</p>;
}
