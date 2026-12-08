/* Solutions page: a bright light-blue hero, the bid lifecycle as an animated strip, and the five solutions as
   glass panels with a photograph, every feature, and an interactive preview for each feature.
   Copy and features come from the shared solutions content. The preview data is illustrative. */
import { useState, type CSSProperties } from "react";
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { useSiteEffects } from "../../shared/site/siteEffects";
import { SOLUTIONS, type Solution } from "../../shared/content/solutions";

/* One accent colour per solution, drawn from the light-blue palette. */
const ACCENTS = ["#2f86ea", "#1fb6c9", "#6a7cf0", "#22b583", "#f2a51a"];

/* Photographs for each solution, resized from the ARECON.AI docs folder. */
const PHOTOS: Record<string, string> = {
  "solutions-pre-tender": "/assets/img/solutions/sl-pre-tender.jpg",
  "solutions-tender-pack": "/assets/img/solutions/sl-tender-pack.jpg",
  "solutions-bid-queries": "/assets/img/solutions/sl-queries.jpg",
  "solutions-factor-analysis": "/assets/img/solutions/sl-cost-analysis.jpg",
  "solutions-submission": "/assets/img/solutions/sl-submission.jpg",
};

/* Ring circumference for a radius of 48 (2 * pi * 48). */
const RING_LENGTH = 302;

const TOTAL_FEATURES = SOLUTIONS.reduce((sum, solution) => sum + solution.points.length, 0);

const GO_CRITERIA = [
  { label: "Scope fit", value: 72, note: "Scope matches delivery capability in most disciplines." },
  { label: "Risk", value: 38, note: "Several high-risk clauses are flagged for legal review." },
  { label: "Margin", value: 54, note: "Estimated margin sits close to the bid threshold." },
];

const PACK_DOCS = [
  { name: "Tender_Conditions.pdf", meta: "84 pages", done: 100 },
  { name: "Drawings_Structural_rev_C.pdf", meta: "212 pages", done: 100 },
  { name: "BOQ_Schedule.xlsx", meta: "37 sheets", done: 72 },
  { name: "Specification_Vol2.docx", meta: "146 pages", done: 38 },
];

const SUGGESTED_QUESTIONS = [
  "Which drawings are missing?",
  "Confirm the BOQ quantities.",
  "Is retention fixed in the conditions?",
];

const QUESTION_ANSWERS: Record<string, string> = {
  "Which drawings are missing?": "Compared with the drawing register, one structural set is not in the pack. Added to the queries log.",
  "Confirm the BOQ quantities.": "Quantities are checked against the schedule. Any differing bill is flagged with its page reference.",
  "Is retention fixed in the conditions?": "The retention clause is quoted with its section number, so the answer can be checked at source.",
};

const FACTORS = [
  { label: "Legal", weight: 82, note: "Contract terms and liability exposure." },
  { label: "Plant & machinery", weight: 64, note: "Equipment availability and hire rates." },
  { label: "Cost", weight: 91, note: "Materials, labour and subcontract pricing." },
];

const CHECKLIST = [
  "Pricing schedule complete",
  "Method statements attached",
  "Insurance certificates included",
  "Form of tender signed",
];

function CheckIcon() {
  return (
    <svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true">
      <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/* Visual 1: pick a criterion to see its note; the verdict updates with the average score. */
function GoNoGoVisual() {
  const [active, setActive] = useState(1);
  const score = Math.round(GO_CRITERIA.reduce((sum, c) => sum + c.value, 0) / GO_CRITERIA.length);
  const go = score >= 60;

  return (
    <div className="sv sv-gonogo">
      <div className="sv-gonogo__bars" role="group" aria-label="Go or no-go criteria">
        {GO_CRITERIA.map((criterion, i) => (
          <button
            key={criterion.label}
            type="button"
            className={`sv-gonogo__bar${i === active ? " is-active" : ""}`}
            style={{ "--h": `${criterion.value}%`, "--d": `${i * 0.18}s` } as CSSProperties}
            aria-pressed={i === active}
            onClick={() => setActive(i)}
          >
            <span className="sv-gonogo__value">{criterion.value}</span>
            <span className="sv-gonogo__label">{criterion.label}</span>
          </button>
        ))}
      </div>
      <div className="sv-gonogo__side">
        <div className="sv-score" style={{ "--p": `${score}%` } as CSSProperties}>
          <strong>{score}</strong>
          <small>score</small>
        </div>
        <p key={active} className="sv-note">
          {GO_CRITERIA[active].note}
        </p>
        <span className={`sv-verdict${go ? " is-go" : " is-review"}`}>{go ? "Go" : "Review"}</span>
      </div>
    </div>
  );
}

/* Visual 2: documents indexed one after another, with a scan line passing over the list. */
function TenderPackVisual() {
  return (
    <div className="sv sv-pack">
      <p className="sv-pack__count">
        <strong>1,248</strong> pages indexed across four documents
      </p>
      <ul className="sv-pack__list">
        {PACK_DOCS.map((doc, i) => (
          <li key={doc.name} style={{ "--d": `${i * 0.25}s`, "--p": `${doc.done}%` } as CSSProperties}>
            <span className="sv-pack__file">{doc.name}</span>
            <span className="sv-pack__meta">{doc.meta}</span>
            <span className="sv-pack__bar">
              <i />
            </span>
          </li>
        ))}
      </ul>
      <span className="sv-pack__scan" aria-hidden="true" />
    </div>
  );
}

/* Visual 3: choose a suggested question; the answer appears after a short typing pause. */
function QueriesVisual() {
  const [thread, setThread] = useState<{ q: string; a: string }[]>([]);
  const [typing, setTyping] = useState(false);
  const remaining = SUGGESTED_QUESTIONS.filter((q) => !thread.some((t) => t.q === q));

  function ask(question: string) {
    setTyping(true);
    window.setTimeout(() => {
      setThread((prev) => [...prev, { q: question, a: QUESTION_ANSWERS[question] }]);
      setTyping(false);
    }, 800);
  }

  return (
    <div className="sv sv-chat">
      <div className="sv-chat__thread" aria-live="polite">
        {thread.length === 0 ? <p className="sv-chat__empty">Choose a question to see how the answer is sourced.</p> : null}
        {thread.map((item) => (
          <div key={item.q} className="sv-chat__pair">
            <span className="sv-bubble sv-bubble--q">{item.q}</span>
            <span className="sv-bubble sv-bubble--a">{item.a}</span>
          </div>
        ))}
        {typing ? (
          <span className="sv-typing" aria-label="Answer being prepared">
            <i />
            <i />
            <i />
          </span>
        ) : null}
      </div>
      <div className="sv-chips">
        {remaining.map((question) => (
          <button key={question} type="button" className="sv-chip" disabled={typing} onClick={() => ask(question)}>
            {question}
          </button>
        ))}
      </div>
    </div>
  );
}

/* Visual 4: choose a factor to see its weighting; the ring shows the selected value. */
function FactorVisual() {
  const [active, setActive] = useState(2);
  const factor = FACTORS[active];

  return (
    <div className="sv sv-factors">
      <div className="sv-ring">
        <svg viewBox="0 0 120 120" aria-hidden="true">
          <circle cx="60" cy="60" r="48" className="sv-ring__track" />
          <circle
            cx="60"
            cy="60"
            r="48"
            className="sv-ring__fill"
            style={{ strokeDashoffset: RING_LENGTH * (1 - factor.weight / 100) } as CSSProperties}
          />
        </svg>
        <div className="sv-ring__text">
          <strong>{factor.weight}%</strong>
          <small>{factor.label}</small>
        </div>
      </div>
      <div className="sv-meters" role="group" aria-label="Factors">
        {FACTORS.map((item, i) => (
          <button
            key={item.label}
            type="button"
            className={`sv-meter${i === active ? " is-active" : ""}`}
            aria-pressed={i === active}
            onClick={() => setActive(i)}
          >
            <span className="sv-meter__head">
              <span>{item.label}</span>
              <span>{item.weight}%</span>
            </span>
            <span className="sv-meter__track">
              <i style={{ "--w": `${item.weight}%`, "--d": `${i * 0.2}s` } as CSSProperties} />
            </span>
          </button>
        ))}
      </div>
      <p key={active} className="sv-factors__note">
        {factor.note}
      </p>
    </div>
  );
}

/* Visual 5: checklist ticks in turn, progress fills, and the check can be run on demand. */
function SubmissionVisual() {
  const [checked, setChecked] = useState(false);

  return (
    <div className="sv sv-submit">
      <ul className="sv-check-list">
        {CHECKLIST.map((item, i) => (
          <li key={item} style={{ "--d": `${i * 0.5}s` } as CSSProperties}>
            <span className="sv-tick">
              <CheckIcon />
            </span>
            {item}
          </li>
        ))}
      </ul>
      <div className="sv-progress" aria-hidden="true">
        <span />
      </div>
      <button
        type="button"
        className={`sv-submit__btn${checked ? " is-done" : ""}`}
        disabled={checked}
        onClick={() => setChecked(true)}
      >
        {checked ? "Checks passed" : "Run pre-submission check"}
      </button>
    </div>
  );
}

function SolutionVisual({ index }: { index: number }) {
  switch (index) {
    case 0:
      return <GoNoGoVisual />;
    case 1:
      return <TenderPackVisual />;
    case 2:
      return <QueriesVisual />;
    case 3:
      return <FactorVisual />;
    default:
      return <SubmissionVisual />;
  }
}

function LifecycleStrip() {
  return (
    <section className="sl-life" aria-labelledby="sl-life-title">
      <div className="container">
        <div className="sl-life__head">
          <span className="sl-eyebrow">The bid lifecycle</span>
          <h2 id="sl-life-title">One tender, followed from first question to final submission.</h2>
        </div>
        <ol className="sl-life__track">
          {SOLUTIONS.map((solution, i) => (
            <li
              key={solution.id}
              className="sl-life__step"
              style={{ "--accent": ACCENTS[i], "--d": `${i * 0.6}s` } as CSSProperties}
            >
              <a href={`#${solution.id}`}>
                <span className="sl-life__dot">{String(i + 1).padStart(2, "0")}</span>
                <span className="sl-life__phase">{solution.phase}</span>
                <strong>{solution.title}</strong>
              </a>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

function SolutionPanel({ solution, index }: { solution: Solution; index: number }) {
  const number = String(index + 1).padStart(2, "0");
  const reversed = index % 2 === 1;
  const photo = PHOTOS[solution.id];

  return (
    <article
      id={solution.id}
      className={`sl-solution${reversed ? " sl-solution--reverse" : ""}`}
      style={{ "--accent": ACCENTS[index] } as CSSProperties}
      data-reveal
    >
      <div className="sl-glass sl-solution__copy">
        {photo ? (
          <div className="sl-solution__photo">
            <img src={photo} alt="" loading="lazy" decoding="async" />
            <span className="sl-solution__tag">
              {number} &middot; {solution.phase}
            </span>
          </div>
        ) : null}
        <h2>{solution.title}</h2>
        <p>{solution.text}</p>
        <ul className="sl-features">
          {solution.points.map((point) => (
            <li key={point}>
              <span className="sl-features__icon">
                <CheckIcon />
              </span>
              {point}
            </li>
          ))}
        </ul>
      </div>

      <div className="sl-glass sl-solution__visual">
        <div className="sl-solution__head">
          <span className="sl-solution__label">Interactive preview</span>
          <span className="sl-live">Live</span>
        </div>
        <SolutionVisual index={index} />
      </div>
    </article>
  );
}

export function SolutionsPage() {
  useSiteEffects();

  return (
    <div className="sl-page">
      <div className="sl-bg" aria-hidden="true">
        <span className="sl-blob sl-blob--1" />
        <span className="sl-blob sl-blob--2" />
        <span className="sl-blob sl-blob--3" />
        <span className="sl-blob sl-blob--4" />
      </div>

      <SiteHeader active="solutions" />
      <main className="sl-main">
        <section className="sl-hero">
          <div className="container sl-hero__grid">
            <div className="sl-hero__copy">
              <span className="sl-eyebrow">Solutions</span>
              <h1>
                <span className="sl-hero__shine">End-to-end intelligence</span> across the entire bid lifecycle.
              </h1>
              <p>
                Five solutions, from the first question on a tender to the final submission. Each one can be used on its
                own, and each one works within the same verified record.
              </p>
              <div className="sl-hero__actions">
                <a className="sl-btn sl-btn--primary" href="/index.html#book-demo">
                  Book a demo
                </a>
                <a className="sl-btn sl-btn--ghost" href="/workflow.html">
                  See how it works
                </a>
              </div>
              <ul className="sl-hero__facts" aria-label="At a glance">
                <li>
                  <strong>{SOLUTIONS.length}</strong>
                  <span>solutions</span>
                </li>
                <li>
                  <strong>{TOTAL_FEATURES}</strong>
                  <span>capabilities</span>
                </li>
                <li>
                  <strong>1</strong>
                  <span>verified record</span>
                </li>
              </ul>
            </div>

            <figure className="sl-hero__media">
              <img src="/assets/img/solutions/sl-hero.jpg" alt="Tower cranes beside teal-screened high-rise blocks under a blue sky" width="1400" height="788" loading="eager" />
              <figcaption className="sl-glass sl-hero__badge">
                <span className="sl-hero__dot" aria-hidden="true" />
                Reviewer approval before every release
              </figcaption>
            </figure>
          </div>
        </section>

        <LifecycleStrip />

        <section className="sl-list" aria-label="The five solutions">
          <div className="container sl-list__inner">
            {SOLUTIONS.map((solution, i) => (
              <SolutionPanel key={solution.id} solution={solution} index={i} />
            ))}
          </div>
        </section>

        <section className="sl-cta">
          <div className="container">
            <div className="sl-glass sl-cta__panel">
              <div>
                <h2>See the whole bid cycle in one place.</h2>
                <p>Book a walkthrough with a member of the team, using one of your own tender packs.</p>
              </div>
              <a className="sl-btn sl-btn--primary" href="/index.html#book-demo">
                Book a demo
              </a>
            </div>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
