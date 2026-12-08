/* Sidebar: brand, the Dashboard, the Operations and Account dropdowns, and the signed-in user with the product tour
   and sign out. Each dropdown opens and closes; it opens by itself when one of its pages is active. */
import { useEffect, useState, type ReactNode } from "react";
import { clearToken } from "../../../shared/session";
import { useHash } from "../router/useHash";
import { navSectionOf, resolveRoute, type NavSection } from "../router/routes";
import { roleLabel, useWorkspaceUser } from "../user";
import {
  DASHBOARD_ITEM,
  FEEDBACK_ITEM,
  OPERATIONS_ITEMS,
  SETTINGS_ITEM,
  SETTINGS_ITEMS,
  type NavItem,
} from "./navItems";

interface WorkspaceSidebarProps {
  onStartTour: () => void;
}

export function WorkspaceSidebar({ onStartTour }: WorkspaceSidebarProps) {
  const user = useWorkspaceUser();
  const hash = useHash();
  const resolved = resolveRoute(hash, user.role).route;
  const active = navSectionOf(resolved);
  const activeSettings = resolved?.kind === "settings" ? resolved.section : null;

  function signOut() {
    clearToken();
    window.location.replace("/login.html");
  }

  const operations = OPERATIONS_ITEMS.filter((item) => !item.roles || item.roles.includes(user.role));
  const operationsActive = operations.some((item) => item.section === active);

  return (
    <aside className="app__side wsh-side">
      <a href="/index.html" className="wsh-brand" aria-label="ARECON AI home">
        <img src="/assets/img/arecon-logo.png" alt="ARECON AI" className="wsh-brand__logo" />
        <span className="wsh-brand__label">Workspace</span>
      </a>

      <nav className="app__nav wsh-nav" id="appNav" aria-label="Workspace">
        <NavButton item={DASHBOARD_ITEM} active={active} />

        <NavDropdown title="Operations" containsActive={operationsActive}>
          {operations.map((item) => (
            <NavButton key={item.section} item={item} active={active} />
          ))}
        </NavDropdown>

        <NavDropdown title="Account" containsActive={active === "settings" || active === "feedback"}>
          <NavButton item={SETTINGS_ITEM} active={active} />
          {active === "settings" ? (
            <div className="wsh-subnav" role="list">
              {SETTINGS_ITEMS.map((item) => (
                <a
                  key={item.section}
                  role="listitem"
                  href={`#/settings/${item.section}`}
                  data-settings={item.section}
                  aria-current={activeSettings === item.section ? "page" : undefined}
                  className={activeSettings === item.section ? "is-active" : undefined}
                >
                  {item.label}
                </a>
              ))}
            </div>
          ) : null}
          <NavButton item={FEEDBACK_ITEM} active={active} />
        </NavDropdown>
      </nav>

      <div className="app__user">
        <b id="userName">{user.sub}</b>
        <span className="muted" id="userRole">
          {roleLabel(user.role)}
        </span>
        <button className="btn btn--ghost btn--sm" id="startTour" type="button" style={{ width: "100%", marginTop: 12 }} onClick={onStartTour}>
          Product tour
        </button>
        <button className="btn btn--ghost btn--sm" id="signOut" type="button" style={{ width: "100%", marginTop: 12 }} onClick={signOut}>
          Sign out
        </button>
      </div>
    </aside>
  );
}

/** A collapsible group. It starts open, and it opens again whenever one of its pages becomes active. */
function NavDropdown({ title, containsActive, children }: { title: string; containsActive: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(true);
  const panelId = `wsh-group-${title.toLowerCase()}`;

  useEffect(() => {
    if (containsActive) setOpen(true);
  }, [containsActive]);

  return (
    <div className={`wsh-nav__group${open ? " is-open" : ""}`}>
      <button
        type="button"
        className="wsh-nav__title"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((value) => !value)}
      >
        <span>{title}</span>
        <svg viewBox="0 0 20 20" width="14" height="14" aria-hidden="true" className="wsh-nav__chevron">
          <path d="M5 8l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      <div id={panelId} className="wsh-nav__panel" hidden={!open}>
        {children}
      </div>
    </div>
  );
}

function NavButton({ item, active }: { item: NavItem; active: NavSection | null }) {
  const current = active === item.section;
  return (
    <a
      href={item.href}
      data-route={item.section}
      aria-current={current ? "page" : undefined}
      className={`wsh-nav__item${current ? " is-active" : ""}`}
    >
      {item.icon}
      <span>{item.label}</span>
    </a>
  );
}
