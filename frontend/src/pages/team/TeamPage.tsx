/* Our team: how ARECON was built, what each profession contributes, and the principles behind every release.
   Copy here is drafted from the team's stated roles. Check it against the real team before publishing. */
import type { CSSProperties } from "react";
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { useSiteEffects } from "../../shared/site/siteEffects";
import { VideoBand } from "../../shared/site/VideoBand";

const BUILD_STEPS = [
  {
    title: "Start with real tender packs",
    text: "ARECON starts from the documents bid teams handle every day: tender packs, drawings, BOQs and specifications.",
  },
  {
    title: "Build the pipeline, then test it",
    text: "Engineers built the steps that ingest, locate, answer and verify. Each step was tested before the next one was added.",
  },
  {
    title: "Keep people in the loop",
    text: "Reviewers approve what is flagged. The system is built to be checked by people, not to replace their judgement.",
  },
];

const PROFESSIONS = [
  {
    role: "AI software engineers",
    tone: "teal",
    contribution: "Build the pipeline that reads a tender pack, finds the answer and records the page it came from.",
    impact: "Every answer can be traced back to its source.",
  },
  {
    role: "Technical leads",
    tone: "navy",
    contribution: "Own the architecture, the quality gates and each release that touches a live bid.",
    impact: "Nothing reaches a bid without passing the checks.",
  },
  {
    role: "Architects",
    tone: "amber",
    contribution: "Review design and drawing clauses against professional practice, and shape which checks matter most.",
    impact: "The drawing checks reflect how buildings are designed.",
  },
  {
    role: "Contractors",
    tone: "coral",
    contribution: "Bring experience of writing and pricing real bids, and shape the bid queries and submission steps.",
    impact: "The product fits how tenders are actually won.",
  },
];

/* Two split sections in the reference layout: framed photograph with a floating card on one side, copy on the other. */
const SPLITS = [
  {
    src: "/assets/img/team/team-photo-1.jpg",
    alt: "A team member in a working environment",
    eyebrow: "Built with people who write bids",
    title: "Bid professionals shape every question the platform answers.",
    text: "Tender writers, estimators and reviewers decide what the analysis must find. Their questions are the starting point for each release.",
    points: [
      "Questions drawn from real tender packs",
      "Answers checked against the quoted source",
      "Reviewers sign off before anything is released",
    ],
    card: ["Which clauses changed in the addendum?", "Is this value quoted in the source?", "Show the pre-tender queries"],
    reverse: false,
  },
  {
    src: "/assets/img/team/team-photo-2.jpg",
    alt: "Team members reviewing work together",
    eyebrow: "Built with people who build",
    title: "Engineers and technical leads ship only what they can audit.",
    text: "Each change is reviewed, tested and logged. Technical leads approve the pipeline, so the analysis stays traceable from upload to report.",
    points: ["Every answer traced to a page", "Every check logged with who and when", "Changes approved before they reach a live bid"],
    card: ["Trace every answer to a page", "Log every check", "Approve before release"],
    reverse: true,
  },
];

const PILLARS = [
  {
    title: "Engineering you can audit",
    text: "Every answer is traced to a page, every check is logged, and the code behind it is reviewed before release.",
  },
  {
    title: "Leadership that signs off",
    text: "Technical leads approve each change to the pipeline, so nothing reaches a live bid untested.",
  },
  {
    title: "Domain judgement built in",
    text: "Architects and contractors review the questions, the checks and the outputs, so the tool reflects real bid practice.",
  },
];

export function TeamPage() {
  useSiteEffects();

  return (
    <div className="tm-page">
      <SiteHeader active="team" />
      <main>
        <VideoBand src="/assets/video/teamwork.mp4" label="The Arecon team at work, video" />

        <section className="tm-story" aria-labelledby="tm-story-title">
          <div className="container">
            <div className="tm-head" data-reveal>
              <span className="tm-eyebrow">How we built it</span>
              <h2 id="tm-story-title">From a tender pack to a platform people trust.</h2>
            </div>
            <ol className="tm-chapters">
              {BUILD_STEPS.map((step, i) => (
                <li key={step.title} className="tm-chapter" data-reveal style={{ "--d": `${i * 0.1}s` } as CSSProperties}>
                  <span className="tm-chapter__num">{String(i + 1).padStart(2, "0")}</span>
                  <h3>{step.title}</h3>
                  <p>{step.text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="tm-professions" aria-labelledby="tm-prof-title">
          <div className="container">
            <div className="tm-head" data-reveal>
              <span className="tm-eyebrow">Each profession, one outcome</span>
              <h2 id="tm-prof-title">Four disciplines, one answer you can trust.</h2>
            </div>
            <div className="tm-prof-grid">
              {PROFESSIONS.map((item, i) => (
                <article
                  key={item.role}
                  className={`tm-prof tm-prof--${item.tone}`}
                  data-reveal
                  style={{ "--d": `${i * 0.08}s` } as CSSProperties}
                >
                  <span className="tm-prof__index" aria-hidden="true">
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  <h3>{item.role}</h3>
                  <p className="tm-prof__contribution">{item.contribution}</p>
                  <p className="tm-prof__impact">
                    <span>In practice</span> {item.impact}
                  </p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {SPLITS.map((split) => (
          <section
            key={split.src}
            className={`tm-split${split.reverse ? " tm-split--reverse" : ""}`}
            aria-label={split.eyebrow}
          >
            <div className="container tm-split__grid">
              <figure className="tm-split__media" data-reveal>
                <div className="tm-split__backdrop" aria-hidden="true">
                  <img src={split.src} alt="" loading="lazy" decoding="async" />
                </div>
                <div className="tm-split__photo">
                  <img src={split.src} alt={split.alt} loading="lazy" decoding="async" />
                </div>
                <ul className="tm-split__card" aria-label="Examples of questions">
                  {split.card.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
              </figure>
              <div className="tm-split__copy" data-reveal>
                <span className="tm-eyebrow">{split.eyebrow}</span>
                <h2>{split.title}</h2>
                <p>{split.text}</p>
                <ul className="tm-split__points">
                  {split.points.map((point) => (
                    <li key={point}>{point}</li>
                  ))}
                </ul>
                <a className="tm-split__link" href="/security.html">
                  See how we keep it under control <span aria-hidden="true">&rarr;</span>
                </a>
              </div>
            </div>
          </section>
        ))}

        <section className="tm-principles" aria-labelledby="tm-principles-title">
          <div className="container">
            <div className="tm-head" data-reveal>
              <span className="tm-eyebrow">How we work</span>
              <h2 id="tm-principles-title">Three commitments behind every release.</h2>
            </div>
            <div className="tm-pillars">
              {PILLARS.map((pillar, i) => (
                <article key={pillar.title} className="tm-pillar" data-reveal style={{ "--d": `${i * 0.1}s` } as CSSProperties}>
                  <span className="tm-pillar__num">{String(i + 1).padStart(2, "0")}</span>
                  <h3>{pillar.title}</h3>
                  <p>{pillar.text}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="tm-cta">
          <div className="container tm-cta__inner">
            <div>
              <h2>Meet the team behind your next bid.</h2>
              <p>Book a walkthrough and talk directly with the people who build and approve the platform.</p>
            </div>
            <a className="tm-btn" href="/index.html#book-demo">
              Book a demo
            </a>
          </div>
        </section>

        <nav className="tm-chapters-nav" aria-label="Previous and next page">
          <div className="container tm-chapters-nav__inner">
            <a href="/solutions.html">&larr; Solutions</a>
            <a href="/workflow.html">How it works &rarr;</a>
          </div>
        </nav>
      </main>
      <SiteFooter />
    </div>
  );
}
