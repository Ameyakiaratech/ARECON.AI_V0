/* Security: three plain questions with direct answers. Choose a question to read its answer. */
import { useState, type KeyboardEvent } from "react";

const QUESTIONS = [
  {
    id: "see",
    question: "What can the AI see?",
    answer: "A handful of redacted excerpts for each question, all from the one tender being analysed. Never the full pack.",
    points: [
      "Excerpts are limited to the tender in question",
      "Personal data is masked before any text leaves Arecon",
    ],
  },
  {
    id: "change",
    question: "What can the AI change?",
    answer: "Nothing in your data. The model has no credentials and no write access to any file or record.",
    points: [
      "It proposes answers. It does not save, edit or delete files",
      "Approved reports are hashed, so any later change is visible",
    ],
  },
  {
    id: "decide",
    question: "Who makes the call?",
    answer: "A person. A reviewer confirms, corrects or excludes every flagged answer before anything is released.",
    points: [
      "Nothing is released until every flag is resolved",
      "Every action is logged with who did it and when",
    ],
  },
];

export function PlainAnswers() {
  const [active, setActive] = useState(0);
  const item = QUESTIONS[active];

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const last = QUESTIONS.length - 1;
    if (event.key === "ArrowRight" || event.key === "ArrowDown") setActive((i) => (i === last ? 0 : i + 1));
    else if (event.key === "ArrowLeft" || event.key === "ArrowUp") setActive((i) => (i === 0 ? last : i - 1));
    else return;
    event.preventDefault();
  };

  return (
    <section className={`sc-plain sc-plain--${item.id}`} aria-labelledby="sc-plain-title">
      <div className="container">
        <div className="sc-plain__head" data-reveal>
          <span className="sc-eyebrow">Three plain questions</span>
          <h2 id="sc-plain-title" className="sc-h2">
            The short answers, before the detail.
          </h2>
        </div>

        <div className="sc-plain__grid">
          <div className="sc-plain__tabs" role="tablist" aria-orientation="vertical" aria-label="Questions">
            {QUESTIONS.map((q, i) => (
              <button
                key={q.id}
                type="button"
                role="tab"
                id={`sc-plain-tab-${q.id}`}
                aria-selected={i === active}
                aria-controls="sc-plain-panel"
                tabIndex={i === active ? 0 : -1}
                className={i === active ? "sc-plain__tab is-active" : "sc-plain__tab"}
                onClick={() => setActive(i)}
                onKeyDown={onKeyDown}
              >
                <span className="sc-plain__tab-num">{String(i + 1).padStart(2, "0")}</span>
                {q.question}
              </button>
            ))}
          </div>

          <div className="sc-plain__panel" role="tabpanel" id="sc-plain-panel" aria-labelledby={`sc-plain-tab-${item.id}`} key={item.id}>
            <p className="sc-plain__answer">{item.answer}</p>
            <ul>
              {item.points.map((point) => (
                <li key={point}>{point}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
