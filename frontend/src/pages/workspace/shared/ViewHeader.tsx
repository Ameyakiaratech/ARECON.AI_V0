/* The page heading used by most workspace views (eyebrow, title, lead and optional actions). */
import type { ReactNode } from "react";

interface ViewHeaderProps {
  eyebrow: string;
  title: string;
  lead?: string;
  actions?: ReactNode;
}

export function ViewHeader({ eyebrow, title, lead, actions }: ViewHeaderProps) {
  return (
    <header className="app__head">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h1 style={{ marginTop: 10 }}>{title}</h1>
        {lead ? <p className="muted" style={{ marginTop: 6 }}>{lead}</p> : null}
      </div>
      {actions}
    </header>
  );
}
