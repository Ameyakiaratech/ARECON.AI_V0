/* Settings (#/settings/account, #/settings/configurations, #/settings/archive). The sidebar lists the three pages. */
import { clearToken, claimsOf, getToken } from "../../../shared/session";
import { formatDate } from "../../../shared/format";
import { restoreItem, useArchive, type ArchivedItem } from "../archive";
import { RECENT_COUNT_OPTIONS, updatePreferences, usePreferences, type SortDirection } from "../preferences";
import type { SettingsSection } from "../router/routes";
import { ViewHeader } from "../shared/ViewHeader";
import { EmptyState } from "../shared/ui";
import { roleLabel, useWorkspaceUser, type WorkspaceUser } from "../user";

const TITLES: Record<SettingsSection, { title: string; lead: string }> = {
  account: { title: "User account", lead: "Your sign-in details and this session." },
  configurations: { title: "Configurations", lead: "How the workspace looks and behaves in this browser." },
  archive: { title: "Archive", lead: "Projects and tenders you have archived. Restore any of them to show it again." },
};

export function SettingsView({ section }: { section: SettingsSection }) {
  const user = useWorkspaceUser();
  const heading = TITLES[section];
  return (
    <>
      <ViewHeader eyebrow="Settings" title={heading.title} lead={heading.lead} />
      {section === "account" ? <AccountSettings user={user} /> : null}
      {section === "configurations" ? <ConfigurationSettings /> : null}
      {section === "archive" ? <ArchiveSettings user={user} /> : null}
    </>
  );
}

function AccountSettings({ user }: { user: WorkspaceUser }) {
  const token = getToken();
  const claims = token ? claimsOf(token) : null;
  const expires = claims?.exp ? new Date(claims.exp * 1000).toISOString() : null;

  function signOut() {
    clearToken();
    window.location.replace("/login.html");
  }

  return (
    <div className="wsh-settings-grid">
      <section className="panel wsh-settings-panel">
        <h2 className="wsh-h2">Profile</h2>
        <dl className="wsh-dl">
          <dt>Username</dt>
          <dd>{user.sub || "Not set"}</dd>
          <dt>Role</dt>
          <dd>{roleLabel(user.role)}</dd>
          <dt>Session ends</dt>
          <dd>{expires ? formatDate(expires) : "Not available"}</dd>
        </dl>
        <p className="small muted" style={{ marginTop: 14 }}>
          Your role decides which pages and actions you can use. Ask an administrator to change it.
        </p>
      </section>

      <section className="panel wsh-settings-panel">
        <h2 className="wsh-h2">Session</h2>
        <p className="small muted">Signing out clears this browser's session. Other devices stay signed in until their sessions end.</p>
        <button className="btn btn--danger" type="button" onClick={signOut} style={{ marginTop: 14 }}>
          Sign out
        </button>
      </section>
    </div>
  );
}

function ConfigurationSettings() {
  const prefs = usePreferences();

  return (
    <div className="wsh-settings-grid">
      <section className="panel wsh-settings-panel">
        <h2 className="wsh-h2">Lists</h2>
        <fieldset className="wsh-field-group">
          <legend>Default alphabetical order</legend>
          <SegmentedChoice<SortDirection>
            value={prefs.sortDirection}
            options={[
              { value: "asc", label: "A to Z" },
              { value: "desc", label: "Z to A" },
            ]}
            onChange={(value) => updatePreferences({ sortDirection: value })}
          />
          <p className="small muted">Applies to pre-tender projects and tender packs. You can change it on each list too.</p>
        </fieldset>
      </section>

      <section className="panel wsh-settings-panel">
        <h2 className="wsh-h2">Dashboard</h2>
        <fieldset className="wsh-field-group">
          <legend>Recent activity shown</legend>
          <SegmentedChoice<number>
            value={prefs.recentCount}
            options={RECENT_COUNT_OPTIONS.map((count) => ({ value: count, label: `${count} items` }))}
            onChange={(value) => updatePreferences({ recentCount: value })}
          />
        </fieldset>
      </section>

      <section className="panel wsh-settings-panel">
        <h2 className="wsh-h2">Sidebar</h2>
        <fieldset className="wsh-field-group">
          <legend>When the workspace opens</legend>
          <SegmentedChoice<boolean>
            value={prefs.sidebarOpen}
            options={[
              { value: true, label: "Sidebar open" },
              { value: false, label: "Sidebar closed" },
            ]}
            onChange={(value) => updatePreferences({ sidebarOpen: value })}
          />
          <p className="small muted">You can also open or close the sidebar with the + button at the bottom left.</p>
        </fieldset>
      </section>
    </div>
  );
}

function ArchiveSettings({ user }: { user: WorkspaceUser }) {
  const archived = useArchive(user.sub);

  if (archived.length === 0) {
    return (
      <EmptyState title="Nothing archived">
        <p className="small">Use Archive on a project or tender list to move it here. You can restore it at any time.</p>
      </EmptyState>
    );
  }

  return (
    <section className="panel">
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Type</th>
              <th>Archived</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {archived.map((item) => (
              <ArchiveRow key={`${item.kind}-${item.id}`} item={item} userSub={user.sub} />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function ArchiveRow({ item, userSub }: { item: ArchivedItem; userSub: string }) {
  return (
    <tr>
      <td style={{ fontWeight: 600 }}>{item.name}</td>
      <td className="small muted">{item.kind === "project" ? "Pre-tender project" : "Tender pack"}</td>
      <td className="small muted">{formatDate(item.archivedAt)}</td>
      <td className="num">
        <button className="btn btn--ghost btn--sm" type="button" onClick={() => restoreItem(userSub, item.kind, item.id)}>
          Restore
        </button>
      </td>
    </tr>
  );
}

interface SegmentedChoiceProps<T extends string | number | boolean> {
  value: T;
  options: { value: T; label: string }[];
  onChange: (value: T) => void;
}

function SegmentedChoice<T extends string | number | boolean>({ value, options, onChange }: SegmentedChoiceProps<T>) {
  return (
    <div className="wsh-segmented" role="radiogroup">
      {options.map((option) => (
        <button
          key={String(option.value)}
          type="button"
          role="radio"
          aria-checked={option.value === value}
          className={`wsh-segmented__item${option.value === value ? " is-active" : ""}`}
          onClick={() => onChange(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
