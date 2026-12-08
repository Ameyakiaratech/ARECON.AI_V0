export function CtaSection() {
  return (
    <section className="ax-cta" id="book-demo" aria-labelledby="cta-title">
      <div className="container ax-cta__inner">
        <div>
          <span className="ax-kicker ax-kicker--light">Ready when you are</span>
          <h2 id="cta-title" className="ax-h2 ax-h2--light">
            Start your next analysis with a record you can defend.
          </h2>
          <p>Sign in to start a tender analysis, or book a demo with the team.</p>
        </div>
        <div className="ax-cta__actions">
          <a className="btn btn--accent" href="/login.html">
            Start tender analysis &rarr;
          </a>
          <a className="btn btn--outline-light" href="/workflow.html">
            See how it works
          </a>
        </div>
      </div>
    </section>
  );
}
