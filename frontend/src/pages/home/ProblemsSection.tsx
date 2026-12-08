import { ProblemLedger } from "./ProblemLedger";

export function ProblemsSection() {
  return (
    <section className="ax-problems-section" id="problems-solved" aria-labelledby="problems-title">
      <div className="container">
        <div className="ax-problems__intro" data-reveal>
          <div>
            <span className="ax-problems__eyebrow">The Challenges We&rsquo;re Transforming</span>
            <h2 id="problems-title" className="ax-problems__h2">
              What&rsquo;s Really Holding Your Bids Back?
            </h2>
          </div>
        </div>
        <ProblemLedger />
      </div>
    </section>
  );
}
