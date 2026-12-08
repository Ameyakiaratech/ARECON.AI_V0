/* Approval bar for a tender in review. Approval is blocked while flagged answers remain unreviewed. */
import { useState } from "react";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import { approveTender } from "./tenderApi";

interface ApproveBarProps {
  tenderId: string;
  awaiting: number;
  onApproved: () => void;
}

export function ApproveBar({ tenderId, awaiting, onApproved }: ApproveBarProps) {
  const [approving, setApproving] = useState(false);

  async function handleApprove(): Promise<void> {
    if (!window.confirm("Approve this analysis? Approval locks the answers and summaries.")) return;
    setApproving(true);
    try {
      await approveTender(tenderId);
      toast("Analysis approved.", "ok");
      onApproved();
    } catch (error) {
      toast(messageOf(error), "error");
    } finally {
      setApproving(false);
    }
  }

  return (
    <section className="panel">
      <div className="between">
        <div>
          <b>Approve the analysis</b>
          <div className="small muted" style={{ marginTop: 4 }}>
            {awaiting > 0
              ? `${awaiting} flagged answer(s) must be reviewed first.`
              : "All flagged answers are reviewed. Approval locks this analysis."}
          </div>
        </div>
        <button
          className="btn btn--primary"
          id="approveBtn"
          type="button"
          disabled={awaiting > 0 || approving}
          onClick={() => void handleApprove()}
        >
          Approve
        </button>
      </div>
    </section>
  );
}
