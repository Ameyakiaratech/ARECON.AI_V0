/* Progress bar and stage cards for a pre-tender run that is queued or running. */
import type { PreRun } from "../types";
import { StageCards, stageItems } from "../shared/StageCards";
import { PRE_STAGES } from "./pretenderLabels";

export function ProjectProgress({ run }: { run: PreRun }) {
  const percent = Math.max(0, Math.min(100, Number.isFinite(run.progress) ? run.progress : 0));
  const activeIndex = PRE_STAGES.findIndex((stage) => stage.stage === run.stage);
  const items = stageItems(
    PRE_STAGES.map((stage) => stage.label),
    activeIndex,
  );

  return (
    <div className="pre-progress">
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 8 }}>
        <span className="small">
          <b>{run.progress_message}</b>
        </span>
        <span className="small muted">{`${percent}% complete`}</span>
      </div>
      <div
        className="pre-progress__track"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
      >
        <div className="pre-progress__fill" style={{ width: `${percent}%` }} />
      </div>
      <StageCards items={items} style={{ marginTop: 14 }} />
    </div>
  );
}
