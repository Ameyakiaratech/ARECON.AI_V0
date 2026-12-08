/* Site footer, shared by the public pages. Lists only pages and links that exist on the website. */
import "../../styles/site-footer.css";
import { LOGO_SRC } from "./SiteHeader";

const EXPLORE = [
  { label: "Our team", href: "/team.html" },
  { label: "Solutions", href: "/solutions.html" },
  { label: "How it works", href: "/workflow.html" },
  { label: "Security", href: "/security.html" },
  { label: "Subscriptions", href: "/subscription.html" },
  { label: "Support", href: "/support.html" },
];

const SOLUTIONS = [
  { label: "Pre-tender analysis", href: "/solutions.html#solutions-pre-tender" },
  { label: "Tender pack analysis", href: "/solutions.html#solutions-tender-pack" },
  { label: "Bid queries", href: "/solutions.html#solutions-bid-queries" },
  { label: "Factor-wise analysis", href: "/solutions.html#solutions-factor-analysis" },
  { label: "Submission documents", href: "/solutions.html#solutions-submission" },
];

const LEGAL = [
  { label: "Privacy Policy", href: "/privacy.html" },
  { label: "Terms of Use", href: "/terms.html" },
  { label: "Cookie Policy", href: "/cookies.html" },
];

export function SiteFooter() {
  const year = new Date().getFullYear();

  return (
    <footer className="sf">
      <div className="sf__inner">
        <div className="sf__grid">
          <div className="sf__brand">
            <a href="/index.html" className="sf__logo" aria-label="ARECON AI home">
              <img src={LOGO_SRC} alt="ARECON AI" width="1094" height="840" />
            </a>
            <p className="sf__tagline">Intelligence for the built environment.</p>
          </div>

          <nav className="sf__col" aria-label="Explore">
            <h2 className="sf__heading">Explore</h2>
            <ul>
              {EXPLORE.map((item) => (
                <li key={item.href}>
                  <a href={item.href}>{item.label}</a>
                </li>
              ))}
            </ul>
          </nav>

          <nav className="sf__col" aria-label="Solutions">
            <h2 className="sf__heading">Solutions</h2>
            <ul>
              {SOLUTIONS.map((item) => (
                <li key={item.href}>
                  <a href={item.href}>{item.label}</a>
                </li>
              ))}
            </ul>
          </nav>

          <div className="sf__col">
            <h2 className="sf__heading">Navi Mumbai office</h2>
            <address className="sf__address">
              Office No. 1106, Haware Infotech Park
              <br />
              Sector 30A, Vashi (Opposite Inorbit Mall)
              <br />
              Navi Mumbai, Maharashtra 400703
            </address>
          </div>
        </div>

        <div className="sf__legal">
          <span>&copy; {year} Kiaratech Solutions. All rights reserved.</span>
          <nav className="sf__legal-links" aria-label="Legal">
            {LEGAL.map((item) => (
              <a key={item.href} href={item.href}>
                {item.label}
              </a>
            ))}
          </nav>
        </div>
      </div>
    </footer>
  );
}
