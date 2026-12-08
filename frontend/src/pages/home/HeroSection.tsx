import { useEffect, useState, type CSSProperties } from "react";
import { TenderDemo } from "./TenderDemo";

const HEADLINE_INTERVAL_MS = 5000;

interface Headline {
  text: string;
  /** The words shown in the highlight style. They must appear in the text. */
  accent: string;
}

const HEADLINES: Headline[] = [
  { text: "Bid Smarter. Build Bigger. Win Better.", accent: "Win Better." },
  { text: "Smarter Construction. Intelligent Bidding. Better Outcomes.", accent: "Better Outcomes." },
  { text: "Stop Chasing Tenders. Start Winning Them.", accent: "Start Winning Them." },
];

/* Cycles through the hero headlines. The heading is re-mounted on each change, so its entrance animation replays. */
function RotatingHeadline() {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setIndex((current) => (current + 1) % HEADLINES.length);
    }, HEADLINE_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, []);

  /* All headlines are stacked in one grid cell, so the heading always takes the height of the longest one.
     Only the active headline is visible, which stops the page from moving as the text changes. */
  return (
    <h1 id="hero-title" className="ax-hero__headline" aria-live="polite">
      {HEADLINES.map((headline, lineIndex) => {
        const [before, after] = headline.text.split(headline.accent);
        const active = lineIndex === index;
        return (
          <span key={headline.text} className={active ? "ax-hero__line is-active" : "ax-hero__line"}>
            {before}
            <span className="ax-hero__hi">{headline.accent}</span>
            {after}
          </span>
        );
      })}
    </h1>
  );
}

/* The headline leads, the copy and actions follow, and the live demo sits centred below them.
   The background photo is /assets/img/hero-background.jpg, under a white wash so the text stays readable. */
export function HeroSection() {
  return (
    <section className="ax-hero" aria-labelledby="hero-title">
      <div className="container ax-hero__grid">
        <div className="ax-hero__copy">
          <span className="ax-kicker" style={{ "--d": "0ms" } as CSSProperties}>
            Intelligence for the built environment
          </span>
          <RotatingHeadline />
          <p className="ax-hero__lead" style={{ "--d": "240ms" } as CSSProperties}>
            Powered by AI-Algorithmic Intelligence, delivering end-to-end bid analysis and trustworthy outcomes.
          </p>
          <div className="ax-hero__actions" style={{ "--d": "360ms" } as CSSProperties}>
            <a className="btn btn--primary" href="/login.html">
              Start tender analysis &rarr;
            </a>
            <a className="btn btn--ghost" href="/index.html#book-demo">
              Book a demo
            </a>
          </div>
        </div>

        <div className="ax-hero__visual" style={{ "--d": "200ms" } as CSSProperties}>
          <div className="window ax-hero__window">
            <TenderDemo />
          </div>
        </div>
      </div>
      <div className="ax-hazard" aria-hidden="true" />
    </section>
  );
}
