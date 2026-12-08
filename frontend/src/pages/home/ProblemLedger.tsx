import { useState, type CSSProperties } from "react";

interface ProblemItem {
  number: string;
  title: string;
  teaser: string;
  problem: string;
  solution: string;
  result: string;
}

/* The problems, the fix and the result for each. Figures and clauses are not used here, so nothing is illustrative. */
const PROBLEMS: ProblemItem[] = [
  {
    number: "01",
    title: "The same pack, read again for every bid.",
    teaser: "Analysts spend their best hours on pages they have already read.",
    problem:
      "Hundreds of pages go back under the same eyes, tender after tender, while the real strategy waits in a queue.",
    solution: "Arecon answers the same approved questions from the pack, the same way, every time it is asked.",
    result: "Your analysts start from cited answers, not from page one.",
  },
  {
    number: "02",
    title: "One transposed digit, with no trail back to the source.",
    teaser: "A figure retyped by hand carries no proof of where it came from.",
    problem:
      "A figure is retyped by hand. It looks right, it reaches the bid, and nobody can say which line it came from.",
    solution: "Every value must match the quoted line in its source document before it can be used.",
    result: "Each figure points back to its page, so a mismatch is caught before submission.",
  },
  {
    number: "03",
    title: "The corrigendum changed the number. Did the bid follow?",
    teaser: "A revised figure is updated in one file, while older working papers keep the old one.",
    problem:
      "A later revision replaces a figure, but the old value survives in the working papers and the summary.",
    solution: "Pre-tender analysis shows the value a corrigendum replaces, beside the value that supersedes it.",
    result: "One current value, with its history, that the whole team agrees on.",
  },
  {
    number: "04",
    title: "Confident summaries with nothing behind them.",
    teaser: "A summary can sound certain while no sentence is tied to a page.",
    problem:
      "A summary reads well, but no reviewer can tell which sentence rests on which page, or whether it was ever checked.",
    solution: "Each sentence is checked against a verified answer before it can be released to the report.",
    result: "Every statement can be traced to its source and defended line by line.",
  },
];

/* A ledger of problems. One opens at a time; its three steps trace the path from problem to result. */
export function ProblemLedger() {
  const [openIndex, setOpenIndex] = useState(0);

  return (
    <ol className="ax-ledger">
      {PROBLEMS.map((item, i) => {
        const open = i === openIndex;
        const buttonId = `ledger-button-${item.number}`;
        const panelId = `ledger-panel-${item.number}`;
        return (
          <li key={item.number} className={open ? "ax-ledger__item is-open" : "ax-ledger__item"}>
            <h3 className="ax-ledger__heading">
              <button
                type="button"
                id={buttonId}
                className="ax-ledger__button"
                aria-expanded={open}
                aria-controls={panelId}
                onClick={() => setOpenIndex(open ? -1 : i)}
              >
                <span className="ax-ledger__num">{item.number}</span>
                <span className="ax-ledger__title">{item.title}</span>
                <span className="ax-ledger__teaser">{item.teaser}</span>
                <span className="ax-ledger__icon" aria-hidden="true" />
              </button>
            </h3>

            <div id={panelId} role="region" aria-labelledby={buttonId} className="ax-ledger__panel">
              <div className="ax-ledger__inner">
                <div className="ax-ledger__cols">
                  <div className="ax-ledger__col" style={{ "--d": "0.25s" } as CSSProperties}>
                    <span className="ax-ledger__label">The problem</span>
                    <p>{item.problem}</p>
                  </div>
                  <div className="ax-ledger__col" style={{ "--d": "0.5s" } as CSSProperties}>
                    <span className="ax-ledger__label">How Arecon solves it</span>
                    <p>{item.solution}</p>
                  </div>
                  <div className="ax-ledger__col ax-ledger__col--result" style={{ "--d": "0.75s" } as CSSProperties}>
                    <span className="ax-ledger__label">Result for the team</span>
                    <p>{item.result}</p>
                  </div>
                </div>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
