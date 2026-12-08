import { AboutVideo } from "./AboutVideo";

export function AboutSection() {
  return (
    <section className="ab-section" id="who-we-are" aria-labelledby="about-title">
      <div className="container">
        <h2 id="about-title" className="ab-h2 ax-about__title">
          The Next Evolution of Tender Intelligence
        </h2>
        <div className="ab-about__grid">
          <div data-reveal="left">
            <p className="ax-wordmark" aria-label="ARECON.AI">
              ARECON<span>.AI</span>
            </p>
            <p className="lead">
              ARECON.AI is an AI-powered tender intelligence platform that helps contractors bid with confidence, from
              the first tender document to the final submission.
            </p>
            <p>
              We turn complex tender packs into structured, cited answers, so bid teams spend their time on strategy
              rather than searching hundreds of pages. Every answer is traced to its source page, and anything the
              documents do not prove is shown as not found.
            </p>
            <p>
              Our expertise sits where AI automation meets construction. We bring together pre-tender screening, bid
              queries, grounded analysis, human review and branded reports in one connected record, giving contractors
              an end-to-end solution.
            </p>
            <p className="ax-about__origin">Built in Navi Mumbai. Engineered for the world.</p>
          </div>
          <AboutVideo />
        </div>
      </div>
    </section>
  );
}
