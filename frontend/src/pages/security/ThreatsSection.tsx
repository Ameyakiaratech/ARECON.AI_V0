/* Security: each named risk paired with the control that answers it. */

const THREATS = [
  {
    risk: "Instructions hidden in a tender",
    control: "Removed. Excerpts are treated as data only.",
  },
  {
    risk: "The model writes or deletes data",
    control: "Not possible. The model has no credentials and no write access.",
  },
  {
    risk: "One tender leaks into another",
    control: "Retrieval is limited to one tender.",
  },
  {
    risk: "Personal data sent to a provider",
    control: "Masked before any text leaves Arecon.",
  },
  {
    risk: "Invented numbers, dates or clauses",
    control: "Every value must appear in its quoted source.",
  },
  {
    risk: "Secrets exposed",
    control: "Read from configuration only, and never logged.",
  },
  {
    risk: "Answers altered after approval",
    control: "Append-only audit trail. Approved reports are hashed.",
  },
];

export function ThreatsSection() {
  return (
    <section className="sc-risks-section" aria-labelledby="sc-risks-title">
      <div className="container">
        <div data-reveal>
          <span className="sc-eyebrow">Threats and controls</span>
          <h2 id="sc-risks-title" className="sc-h2">
            Each risk meets a control.
          </h2>
        </div>
        <div className="sc-risks" data-reveal>
          <div className="sc-risks__head" aria-hidden="true">
            <span>Consideration</span>
            <span>How Arecon handles it</span>
          </div>
          <ul className="sc-risks__list">
            {THREATS.map((threat, i) => (
              <li key={threat.risk} className="sc-risk">
                <span className="sc-risk__num" aria-hidden="true">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <span className="sc-risk__risk">{threat.risk}</span>
                <span className="sc-risk__control">
                  <span className="sc-risk__badge" aria-hidden="true">
                    <svg viewBox="0 0 16 16" width="14" height="14">
                      <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  </span>
                  {threat.control}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
