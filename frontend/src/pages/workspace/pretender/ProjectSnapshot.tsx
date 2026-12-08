/* Section 3: the one-page snapshot, with its figures, indicators, points to note and downloads. */
import { DownloadButton } from "../shared/DownloadButton";
import type { Snapshot, SnapshotFlag } from "../types";
import { downloadSnapshot } from "./pretenderApi";
import { formatDateOnly } from "./pretenderLabels";

interface ProjectSnapshotProps {
  projectId: string;
  snapshot: Snapshot;
}

export function ProjectSnapshot({ projectId, snapshot }: ProjectSnapshotProps) {
  return (
    <section className="panel">
      <div className="panel__head">
        <b>3. Snapshot</b>
        <div className="row">
          <DownloadButton
            className="btn btn--ghost btn--sm"
            label="Download PDF"
            onDownload={() => downloadSnapshot(projectId, "pdf")}
          />
          <DownloadButton
            className="btn btn--ghost btn--sm"
            label="Download JSON"
            onDownload={() => downloadSnapshot(projectId, "json")}
          />
        </div>
      </div>
      <h3 style={{ marginBottom: 6 }}>{snapshot.headline}</h3>
      <p className="muted">{snapshot.summary}</p>
      <div className="kpis" style={{ marginTop: 14 }}>
        {snapshot.figures.map((figure) => (
          <div key={figure.question_id} className="kpi">
            <span>{figure.label}</span>
            <b>{figureValue(figure)}</b>
          </div>
        ))}
      </div>
      {snapshot.indicators.length > 0 ? (
        <p className="small" style={{ marginTop: 14 }}>
          {snapshot.indicators.map((indicator, index) => (
            <span key={`${index}-${indicator.label}`}>
              {index > 0 ? " · " : null}
              <b>{indicator.label}:</b> {indicator.value}
            </span>
          ))}
        </p>
      ) : null}
      <h3 style={{ margin: "18px 0 4px" }}>Points to note</h3>
      {snapshot.flags.length > 0 ? (
        snapshot.flags.map((flag, index) => <FlagRow key={`${index}-${flag.text}`} flag={flag} />)
      ) : (
        <p className="small muted">No points to note.</p>
      )}
      <p className="small muted" style={{ marginTop: 14 }}>{snapshot.disclaimer}</p>
    </section>
  );
}

function figureValue(figure: Snapshot["figures"][number]): string {
  if (figure.status !== "found") return "Not stated";
  return figure.date ? formatDateOnly(figure.date) : figure.value;
}

function FlagRow({ flag }: { flag: SnapshotFlag }) {
  const pillClass =
    flag.type === "opportunity" ? "pill--verified" : flag.type === "missing" ? "pill--reviewed" : "pill--not_found";
  return (
    <div className="row" style={{ alignItems: "flex-start", marginTop: 8 }}>
      <span className={`pill ${pillClass}`}>{flag.type}</span>
      <span>{flag.text}</span>
    </div>
  );
}
