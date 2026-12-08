/* Security: the six layers an analysis passes through, from intake to audit. Three columns, each layer with an icon. */

const LAYERS = [
  {
    title: "Encrypted intake",
    text: "Each file is checked for malware, then encrypted before it is stored.",
    tone: "teal",
    icon: "M7 11V8a5 5 0 0 1 10 0v3M6 11h12v9H6z",
  },
  {
    title: "Scoped retrieval",
    text: "Search is limited to one tender, so documents never mix between projects.",
    tone: "navy",
    icon: "M4 6h16M4 12h10M4 18h6M18 14l3 3-3 3",
  },
  {
    title: "Excerpts only",
    text: "The model receives a few redacted excerpts per question, never the full pack. Personal data is masked before any text leaves Arecon.",
    tone: "amber",
    icon: "M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6zM12 9.5a2.5 2.5 0 1 0 0 5",
  },
  {
    title: "Checked answers",
    text: "Every value must appear in its quoted source. A failed check is retried once, then marked “not found”.",
    tone: "coral",
    icon: "M5 12.5l4.5 4.5L19 7",
  },
  {
    title: "Human approval",
    text: "A reviewer confirms, corrects or excludes each flagged answer before anything is released.",
    tone: "teal",
    icon: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
  },
  {
    title: "Audit trail",
    text: "Every action is logged with who and when. Approved reports are hashed, so later changes are visible.",
    tone: "navy",
    icon: "M6 4h12v16H6zM9 9h6M9 13h6M9 17h3",
  },
];

export function TrustPath() {
  return (
    <section className="sc-trust" aria-labelledby="sc-trust-title">
      <div className="container">
        <div className="sc-trust__head" data-reveal>
          <span className="sc-eyebrow">The trust path</span>
          <h2 id="sc-trust-title" className="sc-h2">
            Six layers stand between a tender and an answer.
          </h2>
          <p>Each layer can stop a bad answer on its own. None of them depends on the model being right.</p>
        </div>
        <ol className="sc-layers">
          {LAYERS.map((layer, i) => (
            <li key={layer.title} className={`sc-layer sc-layer--${layer.tone}`} data-reveal>
              <div className="sc-layer__top">
                <span className="sc-layer__icon" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="22" height="22">
                    <path d={layer.icon} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                <span className="sc-layer__num" aria-hidden="true">
                  {String(i + 1).padStart(2, "0")}
                </span>
              </div>
              <h3 className="sc-layer__title">{layer.title}</h3>
              <p>{layer.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
