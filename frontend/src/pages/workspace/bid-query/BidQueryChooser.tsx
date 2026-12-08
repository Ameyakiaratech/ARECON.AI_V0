/* Bid query chooser: the contractor query is available, the client query is in development. */
import { BidQueryHeader } from "./BidQueryHeader";

export function BidQueryChooser({ onStartContractor }: { onStartContractor: () => void }) {
  return (
    <>
      <BidQueryHeader title="Bid queries" lead="Send pre-bid queries to the client in the standard format." />
      <div className="bq-options">
        <article className="bq-option">
          <span className="pill pill--verified">Available</span>
          <h2>Contractor query</h2>
          <p>
            Raise pre-bid queries on a tender. Complete the form and download the workbook in the standard pre-bid
            format.
          </p>
          <button className="btn btn--primary" type="button" onClick={onStartContractor}>
            Start contractor query
          </button>
        </article>
        <article className="bq-option bq-option--muted">
          <span className="pill pill--neutral">In development</span>
          <h2>Client query</h2>
          <p>Record the client's responses to bidder queries. This option will be added next.</p>
          <button className="btn btn--ghost" type="button" disabled>
            Not yet available
          </button>
        </article>
      </div>
    </>
  );
}
