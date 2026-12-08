/* Tenders list (#/tenders) and the review queue (#/review). Refreshes every 10 seconds.
   Tenders can be searched, sorted A to Z or Z to A, and archived for this user. */
import { useCallback, useMemo, useState } from "react";
import { formatDate } from "../../../shared/format";
import { archiveItem, archivedIds, useArchive } from "../archive";
import { usePreferences } from "../preferences";
import { NameSortBar, sortAndFilterByName } from "../shared/NameSortBar";
import { EmptyState, ErrorNotice, LoadingState } from "../shared/ui";
import { useInterval } from "../shared/useInterval";
import { useLoader } from "../shared/useLoader";
import { ViewHeader } from "../shared/ViewHeader";
import type { Tender } from "../types";
import { canCreate, useWorkspaceUser } from "../user";
import { fetchTenders } from "./tenderApi";
import { StatusPill } from "./tenderLabels";

const REFRESH_MS = 10000;

interface TenderListViewProps {
  queueOnly: boolean;
}

export function TenderListView({ queueOnly }: TenderListViewProps) {
  const user = useWorkspaceUser();
  const load = useCallback(async () => {
    const tenders = await fetchTenders();
    return queueOnly ? tenders.filter((tender) => tender.status === "review") : tenders;
  }, [queueOnly]);
  const { state, reload } = useLoader(load);
  useInterval(reload, REFRESH_MS);
  const [query, setQuery] = useState("");
  const { sortDirection } = usePreferences();
  const archived = useArchive(user.sub);
  const hidden = useMemo(() => archivedIds(archived, "tender"), [archived]);

  const visible = useMemo(() => {
    if (state.status !== "ready") return [];
    const active = state.data.filter((tender) => !hidden.has(tender.id));
    return sortAndFilterByName(active, sortDirection, query);
  }, [state, hidden, sortDirection, query]);

  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorNotice message={state.message} />;

  const title = queueOnly ? "Review queue" : "Tenders";
  const lead = queueOnly
    ? "Tenders that are ready for a reviewer's decision."
    : "Every tender you can access, with its current stage.";
  const showCreate = canCreate(user);
  const hasTenders = state.data.some((tender) => !hidden.has(tender.id));

  return (
    <>
      <ViewHeader
        eyebrow="Workspace"
        title={title}
        lead={lead}
        actions={showCreate ? <a className="btn btn--primary" href="#/new">New analysis</a> : null}
      />
      {hasTenders ? (
        <NameSortBar
          query={query}
          onQueryChange={setQuery}
          direction={sortDirection}
          count={visible.length}
          noun="tenders"
        />
      ) : null}
      <section className="panel">
        {visible.length > 0 ? (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Tender</th>
                  <th>Status</th>
                  <th>Owner</th>
                  <th>Updated</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {visible.map((tender) => (
                  <TenderRow key={tender.id} tender={tender} onArchive={() => archiveItem(user.sub, { kind: "tender", id: tender.id, name: tender.name })} />
                ))}
              </tbody>
            </table>
          </div>
        ) : hasTenders ? (
          <EmptyState title="No tenders match your search">
            <p className="small">Clear the search to see every tender.</p>
          </EmptyState>
        ) : (
          <EmptyState title={queueOnly ? "Nothing waiting for review" : "No tenders yet"}>
            <p className="small">
              {queueOnly
                ? "Approved and in-progress tenders appear here when ready."
                : "Start your first analysis by uploading a tender pack."}
            </p>
            {showCreate ? (
              <a className="btn btn--primary" href="#/new" style={{ marginTop: 14 }}>
                New analysis
              </a>
            ) : null}
          </EmptyState>
        )}
      </section>
    </>
  );
}

function TenderRow({ tender, onArchive }: { tender: Tender; onArchive: () => void }) {
  const href = `#/tender/${tender.id}`;
  return (
    <tr>
      <td>
        <a href={href} style={{ color: "var(--ink)", fontWeight: 600 }}>
          {tender.name}
        </a>
        <div className="small muted">{`${tender.files.length} file(s)`}</div>
      </td>
      <td>
        <StatusPill status={tender.status} />
        <div className="small muted" style={{ marginTop: 6 }}>{tender.progress_message}</div>
      </td>
      <td className="small muted">{tender.created_by}</td>
      <td className="small muted">{formatDate(tender.updated_at)}</td>
      <td className="num">
        <a className="btn btn--ghost btn--sm" href={href}>
          Open
        </a>{" "}
        <button className="btn btn--ghost btn--sm" type="button" onClick={onArchive}>
          Archive
        </button>
      </td>
    </tr>
  );
}
