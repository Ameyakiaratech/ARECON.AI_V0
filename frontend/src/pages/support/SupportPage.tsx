/* Support: the routes to help, a demo request form with contact details, and the offices. */
import { ContactForm } from "../../shared/forms/ContactForm";
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { useSiteEffects } from "../../shared/site/siteEffects";
import { VideoBand } from "../../shared/site/VideoBand";
import { HIGHLIGHT_PATH, LAND_PATH, MAP_VIEWBOX } from "../../shared/map/worldPaths";

const OPTIONS = [
  {
    title: "Get an ARECON.AI demo",
    text: "See the pre-tender and tender analysis run on a sample pack, then decide whether it fits your bids.",
    action: "Request a demo",
    href: "#demo",
    tone: "teal",
  },
  {
    title: "Consultancy with experts",
    text: "Talk to people who understand tender documents, BOQs and bid review, about how to set ARECON up for your work.",
    action: "Ask for consultancy",
    href: "#demo",
    tone: "navy",
  },
  {
    title: "Get connected with the team",
    text: "Send a question to the ARECON.AI team about your account, your documents or the product.",
    action: "Contact the team",
    href: "#demo",
    tone: "amber",
  },
  {
    title: "Guide to choose your plan",
    text: "Compare Basic, Professional and Enterprise, and see which one matches your team size and analysis needs.",
    action: "Compare plans",
    href: "/subscription.html",
    tone: "coral",
  },
];

const OFFICES = [
  {
    name: "London",
    country: "United Kingdom",
    lines: ["60 Tottenham Court Road, Office 250", "Fitzrovia, London", "W1T 2EW"],
    lon: -0.13,
    lat: 51.5,
    labelSide: "right" as const,
  },
  {
    name: "Navi Mumbai",
    country: "India",
    lines: [
      "Office No. 1106, Haware Infotech Park",
      "Sector 30A, Vashi (Opposite Inorbit Mall)",
      "Navi Mumbai, Maharashtra 400703",
    ],
    lon: 73.0,
    lat: 19.0,
    labelSide: "left" as const,
  },
];

/* Matches the projection in worldPaths.ts: 1000 units wide, latitude 84 at the top. */
const VIEW_W = 1000;

function project(lon: number, lat: number) {
  return { x: ((lon + 180) / 360) * VIEW_W, y: ((84 - lat) / 360) * VIEW_W };
}

function OfficesMap() {
  return (
    <svg className="sp-map__svg" viewBox={MAP_VIEWBOX} role="img" aria-label="World map showing ARECON.AI offices in London and Navi Mumbai">
      <path className="sp-map__land" d={LAND_PATH} />
      <path className="sp-map__india" d={HIGHLIGHT_PATH} />
      {OFFICES.map((office) => {
        const { x, y } = project(office.lon, office.lat);
        const labelW = office.name.length * 9 + 26;
        const labelX = office.labelSide === "right" ? x + 18 : x - 18 - labelW;
        return (
          <g key={office.name} className="sp-map__pin">
            <circle cx={x} cy={y} r="13" className="sp-map__halo" />
            <circle cx={x} cy={y} r="5.5" className="sp-map__dot" />
            <rect x={labelX} y={y - 15} width={labelW} height={30} rx="6" className="sp-map__label-bg" />
            <text x={labelX + labelW / 2} y={y + 5} textAnchor="middle" className="sp-map__label">
              {office.name}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function SupportPage() {
  useSiteEffects();

  return (
    <div className="sp-page">
      <SiteHeader active="support" />
      <main>
        <section className="sp-hero" aria-labelledby="sp-title">
          <div className="container">
            <span className="sp-eyebrow">Support</span>
            <h1 id="sp-title">Help for every stage, from first demo to daily use.</h1>
            <p className="sp-lead">
              Choose the route that fits where you are: a demo, expert advice, a message to the team, or help picking a
              plan.
            </p>
          </div>
        </section>

        <VideoBand src="/assets/video/support.mp4" label="ARECON support" />

        <section className="sp-options" aria-labelledby="sp-options-title">
          <div className="container">
            <h2 id="sp-options-title" className="sp-h2">
              How can we help?
            </h2>
            <ul className="sp-grid">
              {OPTIONS.map((option) => (
                <li key={option.title} className={`sp-card sp-card--${option.tone}`} data-reveal>
                  <h3>{option.title}</h3>
                  <p>{option.text}</p>
                  <a className="sp-card__action" href={option.href}>
                    {option.action} <span aria-hidden="true">&rarr;</span>
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="sp-demo" id="demo" aria-labelledby="sp-demo-title">
          <div className="container sp-demo__grid">
            <div className="sp-demo__intro">
              <span className="sp-eyebrow">Request a demo</span>
              <h2 id="sp-demo-title" className="sp-h2">
                Tell us about your bids. We will set up a demo.
              </h2>
              <p>Fields marked * are required. We reply to your work email.</p>
              <dl className="sp-contact">
                <div>
                  <dt>Business</dt>
                  <dd>
                    <a href="mailto:BD@kiaratech.ai">BD@kiaratech.ai</a>
                  </dd>
                </div>
                <div>
                  <dt>Careers</dt>
                  <dd>
                    <a href="mailto:jobs@kiaratech.ai">jobs@kiaratech.ai</a>
                  </dd>
                </div>
              </dl>
            </div>
            <ContactForm defaultInterest="demo" />
          </div>
        </section>

        <section className="sp-offices" aria-labelledby="sp-offices-title">
          <div className="container">
            <div className="sp-offices__text">
              <h2 id="sp-offices-title" className="sp-offices__title">
                Offices
              </h2>
              <p className="sp-offices__lead">Find us in London and Navi Mumbai.</p>
            </div>
            <ul className="sp-addresses">
              {OFFICES.map((office) => (
                <li key={office.name}>
                  <h3>{office.country}</h3>
                  {office.lines.map((line) => (
                    <p key={line}>{line}</p>
                  ))}
                </li>
              ))}
            </ul>
            <div className="sp-map" data-reveal>
              <OfficesMap />
            </div>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
