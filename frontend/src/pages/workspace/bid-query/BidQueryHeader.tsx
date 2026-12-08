/* Bid query page heading. Inside the contractor form and the result, the heading shows the breadcrumb trail. */
import type { MouseEvent } from "react";

interface BidQueryHeaderProps {
  title: string;
  lead: string;
  onBack?: () => void;
}

export function BidQueryHeader({ title, lead, onBack }: BidQueryHeaderProps) {
  return (
    <header className="app__head">
      <div>
        {onBack ? (
          <nav className="bq-crumbs" aria-label="Breadcrumb">
            <a
              href="#/bid-query"
              onClick={(event: MouseEvent<HTMLAnchorElement>) => {
                event.preventDefault();
                onBack();
              }}
            >
              Bid management
            </a>
            <span>/</span>
            <span>Contractor query</span>
          </nav>
        ) : (
          <span className="eyebrow">Bid management</span>
        )}
        <h1 className="bq-title">{title}</h1>
        <p className="muted bq-lead">{lead}</p>
      </div>
    </header>
  );
}
