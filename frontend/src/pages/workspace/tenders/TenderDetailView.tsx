/* Tender detail (#/tender/<id>): progress, files and the review area. Polls every 3 seconds while the pipeline runs. */
import { useCallback } from "react";
import { formatDate } from "../../../shared/format";
import { ErrorNotice, FileTable, LoadingState } from "../shared/ui";
import { StageCards, stageItems } from "../shared/StageCards";
import { useInterval } from "../shared/useInterval";
import { useLoader } from "../shared/useLoader";
import type { Tender } from "../types";
import { fetchTender } from "./tenderApi";
import { TENDER_STAGES, StatusPill, isTenderInProgress } from "./tenderLabels";
import { TenderReviewArea } from "./TenderReviewArea";

const POLL_MS = 3000;

interface TenderDetailViewProps {
  tenderId: string;
}

export function TenderDetailView({ tenderId }: TenderDetailViewProps) {
  const load = useCallback(() => fetchTender(tenderId), [tenderId]);
  const { state, reload } = useLoader(load);
  const inProgress = state.status === "ready" && isTenderInProgress(state.data.status);
  useInterval(reload, inProgress ? POLL_MS : null);

  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorNotice message={state.message} />;

  const tender = state.data;
  return (
    <>
      <TenderHeader tender={tender} />
      {tender.error ? <ErrorNotice message={tender.error} /> : null}
      <section className="panel">
        <div className="panel__head">
          <b>Progress</b>
          <span className="small muted">{inProgress ? "Updates automatically" : ""}</span>
        </div>
        <StageCards items={stageItems(TENDER_STAGES.map((stage) => stage.label), stageIndexOf(tender))} />
      </section>
      <section className="panel" id="filesPanel">
        <div className="panel__head">
          <b>Files</b>
        </div>
        <FileTable files={tender.files} />
      </section>
      <div id="reviewArea">
        <TenderReviewArea key={tender.status} tender={tender} onTenderChanged={reload} />
      </div>
    </>
  );
}

function TenderHeader({ tender }: { tender: Tender }) {
  return (
    <header className="app__head">
      <div>
        <a className="small muted" href="#/tenders">
          &larr; All tenders
        </a>
        <h1 style={{ marginTop: 10 }}>{tender.name}</h1>
        <div className="row" style={{ marginTop: 10 }}>
          <StatusPill status={tender.status} />
          <span className="small muted">{tender.progress_message}</span>
        </div>
      </div>
      <div className="small muted">{`Created ${formatDate(tender.created_at)}`}</div>
    </header>
  );
}

/** Stages before the current one are complete. Approved and ready tenders are complete throughout. */
function stageIndexOf(tender: Tender): number {
  if (tender.status === "approved" || tender.status === "review") return TENDER_STAGES.length;
  return TENDER_STAGES.findIndex((stage) => stage.status === tender.status);
}
