/* Dashboard (#/dashboard), the first page of the workspace. It summarises the projects and tenders the user can
   see, using the same lists as the working pages. Archived items are left out of every count. */
import { useMemo } from "react";
import { formatDate } from "../../../shared/format";
import { archivedIds, useArchive } from "../archive";
import { usePreferences } from "../preferences";
import { fetchProjects } from "../pretender/pretenderApi";
import { ErrorNotice, LoadingState } from "../shared/ui";
import { useLoader } from "../shared/useLoader";
import { ViewHeader } from "../shared/ViewHeader";
import { fetchTenders } from "../tenders/tenderApi";
import type { Project, Tender } from "../types";
import { canCreate, canReview, useWorkspaceUser, type WorkspaceUser } from "../user";

interface Overview {
  projects: Project[];
  tenders: Tender[];
}

async function loadOverview(): Promise<Overview> {
  const [projects, tenders] = await Promise.all([fetchProjects(), fetchTenders()]);
  return { projects, tenders };
}

type RecentItem = { key: string; kind: "Pre-tender" | "Tender pack"; name: string; updatedAt: string; href: string; status: string };

export function DashboardView() {
  const user = useWorkspaceUser();
  const { state } = useLoader(loadOverview);
  const { recentCount } = usePreferences();
  const archived = useArchive(user.sub);
  const hiddenProjects = useMemo(() => archivedIds(archived, "project"), [archived]);
  const hiddenTenders = useMemo(() => archivedIds(archived, "tender"), [archived]);

  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorNotice message={state.message} />;

  const projects = state.data.projects.filter((project) => !hiddenProjects.has(project.id));
  const tenders = state.data.tenders.filter((tender) => !hiddenTenders.has(tender.id));
  const stats = summarise(projects, tenders);
  const recent = recentItems(projects, tenders).slice(0, recentCount);
  const greeting = greetingFor(new Date());

  return (
    <>
      <ViewHeader
        eyebrow="Dashboard"
        title={`${greeting}, ${user.sub || "there"}`}
        lead="Your projects and tender packs at a glance. Open the operations pages from the sidebar."
        actions={<QuickActions user={user} />}
      />

      <section className="wsh-kpis" aria-label="Summary">
        <Kpi label="Pre-tender projects" value={projects.length} hint={`${stats.preTender} screening`} href="#/pretender" />
        <Kpi label="Tender packs" value={tenders.length} hint={`${stats.inProgress} in progress`} href="#/tenders" />
        <Kpi label="Awaiting review" value={stats.review} hint="Ready for a decision" href="#/review" tone="amber" />
        <Kpi label="Approved reports" value={stats.approved} hint="Released to the client" href="#/tenders" tone="green" />
      </section>

      <div className="wsh-dash-grid">
        <section className="panel wsh-dash-panel">
          <h2 className="wsh-h2">Pre-tender stages</h2>
          <StageBars projects={projects} />
        </section>

        <section className="panel wsh-dash-panel">
          <h2 className="wsh-h2">Tender pack status</h2>
          <StatusBars tenders={tenders} />
        </section>

        <section className="panel wsh-dash-panel wsh-dash-panel--wide">
          <div className="wsh-panel-head">
            <h2 className="wsh-h2">Recent activity</h2>
            <span className="small muted">{`Latest ${recentCount} updates`}</span>
          </div>
          {recent.length > 0 ? (
            <ul className="wsh-activity">
              {recent.map((item) => (
                <li key={item.key}>
                  <a href={item.href}>
                    <span className={`wsh-activity__kind wsh-activity__kind--${item.kind === "Pre-tender" ? "pre" : "tender"}`}>
                      {item.kind}
                    </span>
                    <span className="wsh-activity__name">{item.name}</span>
                    <span className="wsh-activity__status">{item.status}</span>
                    <span className="wsh-activity__date small muted">{formatDate(item.updatedAt)}</span>
                  </a>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted small">No activity yet. Start a pre-tender project or a tender analysis to see it here.</p>
          )}
        </section>

        {canReview(user) ? (
          <section className="panel wsh-dash-panel">
            <h2 className="wsh-h2">Needs attention</h2>
            {stats.review + stats.failed > 0 ? (
              <ul className="wsh-attention">
                {stats.review > 0 ? (
                  <li>
                    <a href="#/review">{`${stats.review} tender(s) waiting for review`}</a>
                  </li>
                ) : null}
                {stats.failed > 0 ? (
                  <li>
                    <a href="#/tenders">{`${stats.failed} tender(s) failed and need attention`}</a>
                  </li>
                ) : null}
              </ul>
            ) : (
              <p className="muted small">Nothing needs attention right now.</p>
            )}
          </section>
        ) : null}
      </div>
    </>
  );
}

function QuickActions({ user }: { user: WorkspaceUser }) {
  const create = canCreate(user);
  return (
    <div className="wsh-actions">
      {create ? (
        <a className="btn btn--primary" href="#/pretender/new">
          New pre-tender project
        </a>
      ) : null}
      {create ? (
        <a className="btn btn--ghost" href="#/new">
          Tender pack analysis
        </a>
      ) : null}
      <a className="btn btn--ghost" href="#/bid-query">
        Bid management
      </a>
    </div>
  );
}

function Kpi({
  label,
  value,
  hint,
  href,
  tone,
}: {
  label: string;
  value: number;
  hint: string;
  href: string;
  tone?: "amber" | "green";
}) {
  return (
    <a className={`wsh-kpi${tone ? ` wsh-kpi--${tone}` : ""}`} href={href}>
      <span className="wsh-kpi__label">{label}</span>
      <strong className="wsh-kpi__value">{value}</strong>
      <span className="wsh-kpi__hint">{hint}</span>
    </a>
  );
}

function StageBars({ projects }: { projects: Project[] }) {
  const rows = [
    { label: "Pre-tender", count: projects.filter((p) => p.stage === "pre_tender").length, tone: "blue" },
    { label: "Tender", count: projects.filter((p) => p.stage === "tender").length, tone: "teal" },
    { label: "Closed", count: projects.filter((p) => p.stage === "closed").length, tone: "slate" },
  ];
  return <Bars rows={rows} total={projects.length} empty="No pre-tender projects yet." />;
}

function StatusBars({ tenders }: { tenders: Tender[] }) {
  const rows = [
    { label: "In progress", count: tenders.filter((t) => isInProgress(t.status)).length, tone: "blue" },
    { label: "Awaiting review", count: tenders.filter((t) => t.status === "review").length, tone: "amber" },
    { label: "Approved", count: tenders.filter((t) => t.status === "approved").length, tone: "green" },
    { label: "Failed", count: tenders.filter((t) => t.status === "failed").length, tone: "red" },
  ];
  return <Bars rows={rows} total={tenders.length} empty="No tender packs yet." />;
}

function Bars({
  rows,
  total,
  empty,
}: {
  rows: { label: string; count: number; tone: string }[];
  total: number;
  empty: string;
}) {
  if (total === 0) return <p className="muted small">{empty}</p>;
  return (
    <ul className="wsh-bars">
      {rows.map((row) => {
        const percent = total > 0 ? Math.round((row.count / total) * 100) : 0;
        return (
          <li key={row.label}>
            <div className="wsh-bars__head">
              <span>{row.label}</span>
              <span className="small muted">{`${row.count}`}</span>
            </div>
            <div className="wsh-bars__track">
              <span className={`wsh-bars__fill wsh-bars__fill--${row.tone}`} style={{ width: `${percent}%` }} />
            </div>
          </li>
        );
      })}
    </ul>
  );
}

function isInProgress(status: Tender["status"]): boolean {
  return !["review", "approved", "failed"].includes(status);
}

function summarise(projects: Project[], tenders: Tender[]) {
  return {
    preTender: projects.filter((p) => p.stage === "pre_tender").length,
    review: tenders.filter((t) => t.status === "review").length,
    approved: tenders.filter((t) => t.status === "approved").length,
    failed: tenders.filter((t) => t.status === "failed").length,
    inProgress: tenders.filter((t) => isInProgress(t.status)).length,
  };
}

function recentItems(projects: Project[], tenders: Tender[]): RecentItem[] {
  const items: RecentItem[] = [
    ...projects.map((p) => ({
      key: `p-${p.id}`,
      kind: "Pre-tender" as const,
      name: p.name,
      updatedAt: p.updated_at,
      href: `#/pretender/project/${p.id}`,
      status: stageLabel(p.stage),
    })),
    ...tenders.map((t) => ({
      key: `t-${t.id}`,
      kind: "Tender pack" as const,
      name: t.name,
      updatedAt: t.updated_at,
      href: `#/tender/${t.id}`,
      status: t.status.replace(/_/g, " "),
    })),
  ];
  return items.sort((a, b) => (a.updatedAt < b.updatedAt ? 1 : -1));
}

function stageLabel(stage: Project["stage"]): string {
  switch (stage) {
    case "pre_tender":
      return "Screening";
    case "tender":
      return "Participating";
    case "closed":
      return "Closed";
  }
}

function greetingFor(now: Date): string {
  const hour = now.getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}
