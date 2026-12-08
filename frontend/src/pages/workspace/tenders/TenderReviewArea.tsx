/* The review area of a tender that is ready for review or approved. Reviewers and admins see the approval bar,
   the reports and the answers. Analysts see the reports once the tender is approved. */
import { useCallback } from "react";
import { ErrorNotice } from "../shared/ui";
import { useLoader } from "../shared/useLoader";
import type { Tender } from "../types";
import { canReview, useWorkspaceUser } from "../user";
import { AnswersPanel } from "./AnswersPanel";
import { ApproveBar } from "./ApproveBar";
import { countAwaitingReview } from "./answerRules";
import { fetchAnswers } from "./tenderApi";
import { ReportPanel } from "./ReportPanel";

interface TenderReviewAreaProps {
  tender: Tender;
  onTenderChanged: () => void;
}

export function TenderReviewArea({ tender, onTenderChanged }: TenderReviewAreaProps) {
  const user = useWorkspaceUser();
  if (tender.status !== "review" && tender.status !== "approved") return null;
  if (canReview(user)) return <ReviewerArea tender={tender} onTenderChanged={onTenderChanged} />;
  return tender.status === "approved" ? <ReportPanel tender={tender} /> : null;
}

function ReviewerArea({ tender, onTenderChanged }: TenderReviewAreaProps) {
  const load = useCallback(() => fetchAnswers(tender.id), [tender.id]);
  const { state, reload } = useLoader(load);

  if (state.status === "loading") return null;
  if (state.status === "error") return <ErrorNotice message={state.message} />;

  const answers = state.data;
  return (
    <>
      {tender.status === "review" ? (
        <ApproveBar tenderId={tender.id} awaiting={countAwaitingReview(answers)} onApproved={onTenderChanged} />
      ) : null}
      {tender.status === "approved" ? <ReportPanel tender={tender} /> : null}
      <AnswersPanel tenderId={tender.id} answers={answers} onChanged={reload} />
    </>
  );
}
