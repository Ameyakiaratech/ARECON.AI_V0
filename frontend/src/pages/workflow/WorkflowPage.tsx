/* How it works: the analysis as a scroll story, the benefits for contractors, and the path a user takes. */
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { SiteFooter } from "../../shared/site/SiteFooter";
import { SiteHeader } from "../../shared/site/SiteHeader";
import { useSiteEffects } from "../../shared/site/siteEffects";
import { VideoBand } from "../../shared/site/VideoBand";

/* Each gate is one stage of the analysis, in the order it runs. */
const GATES = [
  {
    title: "Check and protect every file",
    text: "Each upload is checked for malware and encrypted before it is stored.",
    actor: "System",
  },
  {
    title: "Keep the page",
    text: "Every section of text keeps its document and page, so each later answer can point back to its source.",
    actor: "System",
  },
  {
    title: "Ask from excerpts only",
    text: "Each question goes to the model with a few redacted excerpts, never the full tender.",
    actor: "System",
  },
  {
    title: "Check every answer",
    text: "Five checks run on each answer. A failed check is retried once, then marked â€œnot foundâ€.",
    actor: "System",
  },
  {
    title: "A person signs off",
    text: "Reviewers confirm, correct or exclude each flagged answer. Nothing is released until every flag is resolved.",
    actor: "Reviewer",
  },
  {
    title: "Deliver the documents",
    text: "Branded PDF and DOCX reports, and the analysis files, are built from approved answers only.",
    actor: "System",
  },
];

const BENEFITS = [
  {
    title: "Decide earlier",
    text: "Pre-tender analysis answers the first questions on cost, location, scope and timeline before the team commits hours to a bid.",
  },
  {
    title: "Read less, check more",
    text: "The tender pack is consolidated into one document covering legal terms, plant and machinery, site conditions, cost, drawings and BOQ.",
  },
  {
    title: "Ask the client sooner",
    text: "Bid queries list gaps, conflicts and missing drawings, ready to send before the deadline.",
  },
  {
    title: "Submit with confidence",
    text: "Submission documents are built from the verified analysis and released only after reviewer approval.",
  },
];

const PATH = [
  {
    title: "Create a project",
    text: "Name the tender and choose pre-tender screening or a full tender analysis.",
  },
  {
    title: "Upload the documents",
    text: "Add the tender pack, drawings, BOQ and specifications. Each file is checked and encrypted.",
  },
  {
    title: "Review the answers",
    text: "Work through the flagged answers. Each one shows the page it came from.",
  },
  {
    title: "Export and submit",
    text: "Download the branded reports and submission documents once they are approved.",
  },
];

const pad = (n: number) => String(n).padStart(2, "0");

/* Scroll story: the gate in view is shown large on the left, while the list scrolls past on the right. */
function GateStory() {
  const [active, setActive] = useState(0);
  const stepRefs = useRef<(HTMLLIElement | null)[]>([]);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setActive(Number((entry.target as HTMLElement).dataset.index));
        }
      },
      { rootMargin: "-40% 0px -40% 0px" },
    );
    stepRefs.current.forEach((el) => el && observer.observe(el));
    return () => observer.disconnect();
  }, []);

  const current = GATES[active];

  return (
    <div className="wf-story">
      <aside className="wf-story__aside" aria-live="polite">
        <span className="wf-story__count">
          Gate {pad(active + 1)} <span>/ {pad(GATES.length)}</span>
        </span>
        <p className="wf-story__title">{current.title}</p>
        <span className={current.actor === "Reviewer" ? "wf-who is-reviewer" : "wf-who"}>{current.actor}</span>
        <div className="wf-story__track" aria-hidden="true">
          {GATES.map((gate, i) => (
            <span key={gate.title} className={i <= active ? "is-on" : undefined} />
          ))}
        </div>
      </aside>

      <ol className="wf-story__steps">
        {GATES.map((gate, i) => (
          <li
            key={gate.title}
            data-index={i}
            ref={(el) => {
              stepRefs.current[i] = el;
            }}
            className={i === active ? "wf-step is-active" : "wf-step"}
          >
            <span className="wf-step__num">{pad(i + 1)}</span>
            <h3>{gate.title}</h3>
            <p>{gate.text}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}

/* Path: a vertical set of tabs. Choose a step to read it in the panel. Arrow keys move between steps. */
function PathTabs() {
  const [active, setActive] = useState(0);
  const step = PATH[active];

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const last = PATH.length - 1;
    if (event.key === "ArrowDown" || event.key === "ArrowRight") setActive((i) => (i === last ? 0 : i + 1));
    else if (event.key === "ArrowUp" || event.key === "ArrowLeft") setActive((i) => (i === 0 ? last : i - 1));
    else if (event.key === "Home") setActive(0);
    else if (event.key === "End") setActive(last);
    else return;
    event.preventDefault();
  };

  return (
    <div className="wf-path">
      <div className="wf-path__tabs" role="tablist" aria-orientation="vertical" aria-label="Steps">
        {PATH.map((item, i) => (
          <button
            key={item.title}
            type="button"
            role="tab"
            id={`wf-path-tab-${i}`}
            aria-selected={i === active}
            aria-controls="wf-path-panel"
            tabIndex={i === active ? 0 : -1}
            className={i === active ? "wf-path__tab is-active" : "wf-path__tab"}
            onClick={() => setActive(i)}
            onKeyDown={onKeyDown}
          >
            <span className="wf-path__tab-num">{pad(i + 1)}</span>
            <span className="wf-path__tab-title">{item.title}</span>
          </button>
        ))}
      </div>

      <div className="wf-path__panel" role="tabpanel" id="wf-path-panel" aria-labelledby={`wf-path-tab-${active}`} key={active}>
        <span className="wf-path__big" aria-hidden="true">
          {pad(active + 1)}
        </span>
        <span className="wf-path__count">
          Step {pad(active + 1)} of {pad(PATH.length)}
        </span>
        <h3>{step.title}</h3>
        <p>{step.text}</p>
      </div>
    </div>
  );
}

export function WorkflowPage() {
  useSiteEffects();

  return (
    <div className="wf-page">
      <SiteHeader active="workflow" />
      <main>
        <section className="wf-hero" aria-labelledby="wf-hero-title">
          <div className="container wf-hero__grid">
            <h1 id="wf-hero-title" className="wf-tagline">
              Precision in Analysis. Confidence in Every Decision.
            </h1>
            <p className="wf-hero__lead">
              Six gates turn a raw tender into a cited analysis. Every answer keeps its source page, and a reviewer
              approves what is released.
            </p>
          </div>
        </section>

        <VideoBand src="/assets/video/how-it-works.mp4" label="How Arecon works, video" />

        <section className="wf-demo" aria-labelledby="wf-demo-title">
          <div className="container wf-demo__head" data-reveal>
            <span className="wf-eyebrow">See it run</span>
            <h2 id="wf-demo-title">The ARECON application, end to end.</h2>
          </div>
          <div className="wf-demo__stage" data-reveal>
            <video
              src="/assets/video/arecon-demo-v5.mp4"
              controls
              playsInline
              preload="metadata"
              aria-label="Demo of the ARECON application"
            />
          </div>
        </section>

        <section className="wf-section" aria-labelledby="wf-engine-title">
          <div className="container">
            <div className="wf-head" data-reveal>
              <span className="wf-eyebrow">The engine</span>
              <h2 id="wf-engine-title">Six gates. Every answer traced to its page.</h2>
            </div>
            <GateStory />
          </div>
        </section>

        <section className="wf-section wf-section--soft" aria-labelledby="wf-contractors-title">
          <div className="container">
            <div className="wf-head" data-reveal>
              <span className="wf-eyebrow">For contractors</span>
              <h2 id="wf-contractors-title">Built for the people who carry the bid.</h2>
            </div>
            <ul className="wf-bento">
              {BENEFITS.map((benefit, i) => (
                <li key={benefit.title}>
                  <article className="wf-benefit" tabIndex={0} data-reveal>
                    <span className="wf-benefit__num">{pad(i + 1)}</span>
                    <h3>{benefit.title}</h3>
                    <p>{benefit.text}</p>
                  </article>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="wf-section" aria-labelledby="wf-path-title">
          <div className="container">
            <div className="wf-head" data-reveal>
              <span className="wf-eyebrow">Your path</span>
              <h2 id="wf-path-title">Four steps from upload to submission.</h2>
            </div>
            <PathTabs />
          </div>
        </section>

        <section className="wf-cta" aria-labelledby="wf-cta-title">
          <div className="container wf-cta__inner">
            <div>
              <h2 id="wf-cta-title">See the six gates run on your own tender pack.</h2>
              <p>We will walk through each gate with one of your documents.</p>
            </div>
            <div className="wf-cta__actions">
              <a className="wf-btn wf-btn--primary" href="/index.html#book-demo">
                Book a demo
              </a>
              <a className="wf-btn wf-btn--ghost" href="/login.html">
                Start tender analysis
              </a>
            </div>
          </div>
        </section>

        <nav className="wf-chapters" aria-label="Previous and next page">
          <div className="container wf-chapters__nav">
            <a href="/team.html">&larr; Our team</a>
            <a href="/security.html">Security &rarr;</a>
          </div>
        </nav>
      </main>
      <SiteFooter />
    </div>
  );
}
