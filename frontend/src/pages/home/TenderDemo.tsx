/* Animated preview of the tender analysis flow. It loops every 12 seconds:
   1. the tender files are ingested and parsed,
   2. a page is scanned and the clauses that matter are located and highlighted,
   3. the answers appear with a colour-coded status (label always shown, never colour alone).
   Hovering the preview pauses the loop; hovering a highlight shows the clause it refers to.
   Timing lives in brand.css (td-* keyframes). With reduced motion, the final state is shown without animation. */

const STEPS = ["Ingest", "Locate", "Answer", "Verify"];

const FILES = [
  { name: "tender_notice.pdf", kind: "pdf" },
  { name: "conditions_of_contract.pdf", kind: "pdf" },
  { name: "boq_schedule.xlsx", kind: "xls" },
];

const ANSWERS = [
  {
    question: "Bid security amount",
    answer: "Rs 25,00,000, payable by 12/03/2026",
    source: "tender_notice.pdf, p. 14",
    status: "verified",
    label: "Verified",
  },
  {
    question: "Bid security due date",
    answer: "Not found in tender documents",
    source: "Flagged for reviewer confirmation",
    status: "not-found",
    label: "Not found",
  },
  {
    question: "Retention",
    answer: "10% of each running bill",
    source: "Clause 14.2, p. 61",
    status: "reviewed",
    label: "Reviewed",
  },
];

export function TenderDemo() {
  return (
    <div
      className="td"
      role="img"
      aria-label="Animated preview: tender files are ingested, clauses are located and highlighted, and answers are shown as verified, not found or reviewed."
    >
      <div className="td__bar">
        <i />
        <i />
        <i />
        <span>Sample tender &middot; live analysis</span>
        <span className="td__hint">Hover to pause</span>
      </div>

      <div className="td__body">
        <ol className="td__steps">
          {STEPS.map((step, index) => (
            <li key={step} className={`td__step td__step--${index + 1}`}>
              <span className="td__dot">{index + 1}</span>
              {step}
            </li>
          ))}
        </ol>

        <div className="td__files" aria-hidden="true">
          {FILES.map((file, index) => (
            <div key={file.name} className={`td__file td__file--${index + 1}`}>
              <div className="td__file-top">
                <span className={`td__kind td__kind--${file.kind}`}>{file.kind.toUpperCase()}</span>
                <span className="td__file-name">{file.name}</span>
              </div>
              <span className="td__track">
                <span className="td__fill" />
              </span>
            </div>
          ))}
        </div>

        <div className="td__grid">
          <div className="td__page" aria-hidden="true">
            <div className="td__page-head">
              <span>Page 61 of 96</span>
              <span>Locating clauses</span>
            </div>
            <span className="td__scan" />
            <span className="td__ring" />
            <span className="td__ln" />
            <span className="td__ln td__ln--short" />
            <span className="td__ln td__ln--a" data-label="Clause 14.2 · Retention" />
            <span className="td__ln" />
            <span className="td__ln td__ln--short" />
            <span className="td__ln td__ln--b" data-label="Bid security · Rs 25,00,000" />
            <span className="td__ln" />
            <span className="td__ln td__ln--c" data-label="Clause 22 · Submission terms" />
            <span className="td__ln td__ln--short" />
            <div className="td__chips">
              <span className="td__chip td__chip--a">Clause 14.2 found</span>
              <span className="td__chip td__chip--b">Bid security found</span>
              <span className="td__chip td__chip--c">Clause 22 found</span>
            </div>
          </div>

          <div className="td__answers">
            {ANSWERS.map((item, index) => (
              <article key={item.question} className={`td__ans td__ans--${index + 1}`}>
                <div className="td__ans-head">
                  <span className="td__q">{item.question}</span>
                  <span className={`td__pill td__pill--${item.status}`}>{item.label}</span>
                </div>
                <div className="td__a">{item.answer}</div>
                <div className="td__src">{item.source}</div>
              </article>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
