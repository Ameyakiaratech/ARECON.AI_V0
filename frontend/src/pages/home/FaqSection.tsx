import { useState } from "react";

const FAQ_ITEMS = [
  {
    question: "Is Arecon a general AI summariser?",
    answer: "No. Structured prompts, redacted excerpts and a check on every answer.",
  },
  {
    question: "What happens when an answer is not in the documents?",
    answer: "It is marked not found and flagged for a reviewer.",
  },
  {
    question: "Who needs to be involved?",
    answer: "Analysts run it, and reviewers approve it.",
  },
  {
    question: "Where are uploads and reports stored?",
    answer: "Encrypted before storage. Reports are saved in your SharePoint.",
  },
];

export function FaqSection() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section className="faq" id="questions" aria-labelledby="faq-title">
      <div className="container faq__grid">
        <header className="faq__intro" data-reveal="left">
          <span className="faq__eyebrow">Common questions</span>
          <h2 id="faq-title" className="faq__title">
            What clients ask before they start.
          </h2>
          <p className="faq__lead">Short answers here. Book a demo to talk through anything in more detail.</p>
        </header>

        <ol className="faq__list" data-reveal="right">
          {FAQ_ITEMS.map((item, i) => {
            const isOpen = openIndex === i;
            const panelId = `faq-panel-${i}`;
            const buttonId = `faq-button-${i}`;
            return (
              <li key={item.question} className={isOpen ? "faq__item is-open" : "faq__item"}>
                <h3 className="faq__heading">
                  <button
                    id={buttonId}
                    type="button"
                    className="faq__trigger"
                    aria-expanded={isOpen}
                    aria-controls={panelId}
                    onClick={() => setOpenIndex(isOpen ? null : i)}
                  >
                    <span className="faq__num" aria-hidden="true">
                      {String(i + 1).padStart(2, "0")}
                    </span>
                    <span className="faq__question">{item.question}</span>
                    <span className="faq__icon" aria-hidden="true" />
                  </button>
                </h3>
                <div id={panelId} role="region" aria-labelledby={buttonId} className="faq__panel">
                  <div className="faq__panel-inner">
                    <p>{item.answer}</p>
                  </div>
                </div>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
