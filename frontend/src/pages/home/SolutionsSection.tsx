import { SOLUTIONS } from "../../shared/content/solutions";

export function SolutionsSection() {
  return (
    <section className="ax-solutions-section" id="solutions" aria-labelledby="solutions-title">
      <div className="container">
        <div className="ax-solutions__intro" data-reveal>
          <span className="ax-solutions__eyebrow">Intelligence in Action.</span>
          <h2 id="solutions-title" className="ax-solutions__h2">
            End-to-End Intelligence Across the Entire Bid Lifecycle.
          </h2>
        </div>

        <div className="ax-solutions__grid">
          {SOLUTIONS.map((solution, i) => {
            const number = String(i + 1).padStart(2, "0");
            return (
              <article
                key={solution.id}
                id={solution.id}
                className={solution.image ? "ax-solution-card ax-solution-card--media" : "ax-solution-card ax-solution-card--text"}
                data-reveal
              >
                {solution.image ? (
                  <div className="ax-solution-card__media">
                    <img src={solution.image} alt="" loading="lazy" decoding="async" />
                    <span className="ax-solution-card__num">{number}</span>
                  </div>
                ) : null}
                <div className="ax-solution-card__body">
                  {solution.image ? null : <span className="ax-solution-card__index">{number}</span>}
                  <span className="ax-solution-card__phase">{solution.phase}</span>
                  <h3>{solution.title}</h3>
                  <p>{solution.text}</p>
                  <ul>
                    {solution.points.map((point) => (
                      <li key={point}>{point}</li>
                    ))}
                  </ul>
                </div>
              </article>
            );
          })}
        </div>

        <div className="ax-solutions__foot" data-reveal>
          <a className="ax-solutions__all" href="/solutions.html">
            View all capabilities &rarr;
          </a>
        </div>
      </div>
    </section>
  );
}
