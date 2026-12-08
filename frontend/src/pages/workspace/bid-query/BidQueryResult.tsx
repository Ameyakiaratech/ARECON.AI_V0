/* Workbook ready: summary of the generated file, with edit, new and download actions. */
import { BidQueryHeader } from "./BidQueryHeader";
import type { WorkbookFile } from "./bidQueryModel";

interface BidQueryResultProps {
  result: WorkbookFile;
  onEdit: () => void;
  onNew: () => void;
  onDownload: () => void;
  onBackToChooser: () => void;
}

export function BidQueryResult({ result, onEdit, onNew, onDownload, onBackToChooser }: BidQueryResultProps) {
  return (
    <>
      <BidQueryHeader
        title="Workbook ready"
        lead="Download the completed workbook. Each generation creates a new file in the standard format."
        onBack={onBackToChooser}
      />
      <section className="panel bq-panel bq-result">
        <div className="notice notice--ok" role="status">
          The workbook was generated from your form.
        </div>
        <dl className="bq-summary">
          <div>
            <dt>Vendor</dt>
            <dd>{result.vendor}</dd>
          </div>
          <div>
            <dt>Project</dt>
            <dd>{result.project}</dd>
          </div>
          <div>
            <dt>Queries</dt>
            <dd>{result.count}</dd>
          </div>
          <div>
            <dt>File</dt>
            <dd className="bq-file">{result.filename}</dd>
          </div>
        </dl>
        <div className="bq-actions">
          <button className="btn btn--ghost" type="button" onClick={onEdit}>
            Edit queries
          </button>
          <button className="btn btn--ghost" type="button" onClick={onNew}>
            New query
          </button>
          <button className="btn btn--primary" type="button" onClick={onDownload}>
            Download Excel
          </button>
        </div>
      </section>
    </>
  );
}
