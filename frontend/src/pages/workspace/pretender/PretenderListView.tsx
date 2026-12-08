/* Pre-tender projects list (#/pretender). Admins can delete any project; analysts only their own.
   Projects can be searched, sorted A to Z or Z to A, and archived for this user. */
import { useMemo, useState } from "react";
import { formatDate } from "../../../shared/format";
import { archiveItem, archivedIds, useArchive } from "../archive";
import { usePreferences } from "../preferences";
import { EmptyState, ErrorNotice, LoadingState } from "../shared/ui";
import { NameSortBar, sortAndFilterByName } from "../shared/NameSortBar";
import { useLoader } from "../shared/useLoader";
import { ViewHeader } from "../shared/ViewHeader";
import type { Project } from "../types";
import { canChangeProject, canCreate, useWorkspaceUser } from "../user";
import { DeleteProjectDialog } from "./DeleteProjectDialog";
import { fetchProjects } from "./pretenderApi";
import { StagePill } from "./pretenderLabels";

export function PretenderListView() {
  const user = useWorkspaceUser();
  const { state, reload } = useLoader(fetchProjects);
  const [deleting, setDeleting] = useState<Project | null>(null);
  const [query, setQuery] = useState("");
  const { sortDirection } = usePreferences();
  const archived = useArchive(user.sub);
  const hidden = useMemo(() => archivedIds(archived, "project"), [archived]);

  const visible = useMemo(() => {
    if (state.status !== "ready") return [];
    const active = state.data.filter((project) => !hidden.has(project.id));
    return sortAndFilterByName(active, sortDirection, query);
  }, [state, hidden, sortDirection, query]);

  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorNotice message={state.message} />;

  const showCreate = canCreate(user);
  const hasProjects = state.data.some((project) => !hidden.has(project.id));

  return (
    <>
      <ViewHeader
        eyebrow="Pre-tender"
        title="Pre-tender projects"
        lead="Screen each opportunity before you buy the tender. Tender analysis unlocks only after a participate decision."
        actions={showCreate ? <a className="btn btn--primary" href="#/pretender/new">New project</a> : null}
      />
      {hasProjects ? (
        <NameSortBar
          query={query}
          onQueryChange={setQuery}
          direction={sortDirection}
          count={visible.length}
          noun="projects"
        />
      ) : null}
      <section className="panel">
        {visible.length > 0 ? (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Project</th>
                  <th>Stage</th>
                  <th>Owner</th>
                  <th>Updated</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {visible.map((project) => {
                  const href = `#/pretender/project/${project.id}`;
                  return (
                    <tr key={project.id}>
                      <td>
                        <a href={href} style={{ color: "var(--ink)", fontWeight: 600 }}>
                          {project.name}
                        </a>
                        <div className="small muted">{`${project.files.length} document(s)`}</div>
                      </td>
                      <td>
                        <StagePill stage={project.stage} />
                      </td>
                      <td className="small muted">{project.created_by}</td>
                      <td className="small muted">{formatDate(project.updated_at)}</td>
                      <td className="num">
                        <a className="btn btn--ghost btn--sm" href={href}>
                          Open
                        </a>{" "}
                        <button
                          className="btn btn--ghost btn--sm"
                          type="button"
                          onClick={() => archiveItem(user.sub, { kind: "project", id: project.id, name: project.name })}
                        >
                          Archive
                        </button>
                        {canChangeProject(user, project) ? (
                          <>
                            {" "}
                            <button
                              className="btn btn--danger btn--sm"
                              type="button"
                              onClick={() => setDeleting(project)}
                            >
                              Delete
                            </button>
                          </>
                        ) : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : hasProjects ? (
          <EmptyState title="No projects match your search">
            <p className="small">Clear the search to see every project.</p>
          </EmptyState>
        ) : (
          <EmptyState title="No pre-tender projects yet">
            <p className="small">Upload the public pre-tender documents of a tender to get a one-page snapshot.</p>
            {showCreate ? (
              <a className="btn btn--primary" href="#/pretender/new" style={{ marginTop: 14 }}>
                New project
              </a>
            ) : null}
          </EmptyState>
        )}
      </section>
      {deleting ? (
        <DeleteProjectDialog
          project={deleting}
          onClose={() => setDeleting(null)}
          onDeleted={() => {
            setDeleting(null);
            reload();
          }}
        />
      ) : null}
    </>
  );
}
