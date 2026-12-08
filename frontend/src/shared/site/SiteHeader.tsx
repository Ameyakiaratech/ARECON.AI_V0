/* Site header for the public pages: ARECON AI logo, the Solutions mega menu, and the header actions.
   Navigation order: Our team, Solutions, How it works, then Book a demo and Start tender analysis. */
import { useEffect, useRef, useState, type ReactNode } from "react";
import { SOLUTIONS } from "../content/solutions";
import "../../styles/mega-menu.css";
import "../../styles/header-actions.css";
import "../../styles/header-motion.css";

export const LOGO_SRC = "/assets/img/arecon-logo.png";

export type NavKey = "solutions" | "workflow" | "team" | "security" | "subscription" | "support";

interface SiteHeaderProps {
  /** The navigation item for the current page. */
  active?: NavKey;
}

const SCROLLED_AFTER_PX = 8;

/* Pointer grace period: the panel stays open while the pointer crosses the gap between trigger and panel. */
const MENU_CLOSE_DELAY_MS = 220;

function MegaMenu({ label, wide = false, children }: { label: string; wide?: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const closeTimer = useRef<number | undefined>(undefined);

  const cancelClose = () => {
    window.clearTimeout(closeTimer.current);
  };
  const openMenu = () => {
    cancelClose();
    setOpen(true);
  };
  const scheduleClose = () => {
    cancelClose();
    closeTimer.current = window.setTimeout(() => setOpen(false), MENU_CLOSE_DELAY_MS);
  };

  useEffect(() => cancelClose, []);

  useEffect(() => {
    if (!open) return;
    const onPointer = (event: MouseEvent) => {
      if (!wrapRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const panelClass = wide ? "ax-menu__panel ax-menu__panel--wide" : "ax-menu__panel";

  return (
    <div
      className={wide ? "ax-menu ax-menu--wide" : "ax-menu"}
      ref={wrapRef}
      onMouseEnter={openMenu}
      onMouseLeave={scheduleClose}
      onFocus={openMenu}
      onBlur={(event) => {
        if (!wrapRef.current?.contains(event.relatedTarget as Node)) scheduleClose();
      }}
    >
      <button type="button" className="ax-nav__link" aria-expanded={open} onClick={openMenu}>
        {label}
        <span className="ax-nav__chevron" aria-hidden="true" />
      </button>
      {open ? <div className={panelClass}>{children}</div> : null}
    </div>
  );
}

/* Full-width Solutions panel, built from the same data as the homepage and the Solutions page. */
function SolutionsMega() {
  return (
    <div className="ax-mega">
      <p className="ax-mega__label">Solutions</p>
      <ul className="ax-mega__grid">
        {SOLUTIONS.map((solution, i) => (
          <li key={solution.id}>
            <a href={`/solutions.html#${solution.id}`}>
              <span className="ax-mega__num">{String(i + 1).padStart(2, "0")}</span>
              <strong className="ax-mega__title">{solution.title}</strong>
              <ul className="ax-mega__points">
                {solution.points.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            </a>
          </li>
        ))}
      </ul>
      <div className="ax-mega__foot">
        <a href="/solutions.html">View all capabilities &rarr;</a>
      </div>
    </div>
  );
}

export function SiteHeader({ active }: SiteHeaderProps) {
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > SCROLLED_AFTER_PX);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const current = (key: NavKey) => (active === key ? "page" : undefined);
  const headerClass = ["ax-header", scrolled ? "is-scrolled" : "", menuOpen ? "is-open" : ""]
    .filter(Boolean)
    .join(" ");

  return (
    <>
      <header className={headerClass} id="siteHeader">
        <div className="container ax-header__bar">
          <a href="/index.html" className="ax-brand" aria-label="ARECON AI home">
            <img src={LOGO_SRC} alt="ARECON AI" width="1094" height="840" />
          </a>

          <nav className="ax-nav" aria-label="Primary">
            <a className="ax-nav__link" href="/team.html" aria-current={current("team")}>
              Our team
            </a>
            <MegaMenu label="Solutions" wide>
              <SolutionsMega />
            </MegaMenu>
            <a className="ax-nav__link" href="/workflow.html" aria-current={current("workflow")}>
              How it works
            </a>
            <a className="ax-nav__link" href="/security.html" aria-current={current("security")}>
              Security
            </a>
            <a className="ax-nav__link" href="/subscription.html" aria-current={current("subscription")}>
              Subscriptions
            </a>
            <a className="ax-nav__link" href="/support.html" aria-current={current("support")}>
              Support
            </a>
          </nav>

          <div className="ax-header__actions">
            <a className="ax-header__demo" href="/index.html#book-demo">
              Book a demo
            </a>
            <a className="ax-header__start" href="/login.html">
              Start tender analysis
              <span aria-hidden="true">&rarr;</span>
            </a>
          </div>

          <button
            type="button"
            className="ax-menu-toggle"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span />
          </button>
        </div>
      </header>
      <div className="progress" id="progress" aria-hidden="true" />
    </>
  );
}
