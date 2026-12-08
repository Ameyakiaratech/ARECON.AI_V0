/* Plan cards, comparison table and plan chooser. Used by the public subscription page and the workspace.
   Markup and classes match the previous plans.js output. */
import { useState } from "react";
import { COMPARE, PLANS, QUESTIONS, recommend, type ChoiceAnswers, type CompareValue, type Plan } from "./plans.data";

export type PlansMode = "site" | "workspace";

interface PlansSectionProps {
  /** "site" adds the sign-in call to action on each plan card. */
  mode?: PlansMode;
}

function CheckIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      width="12"
      height="12"
      fill="none"
      stroke="currentColor"
      strokeWidth={3}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M5 12l5 5 9-10" />
    </svg>
  );
}

function InDevelopment() {
  return <span className="pill pill--neutral plan-soon">In development</span>;
}

function PlanCard({ plan, mode }: { plan: Plan; mode: PlansMode }) {
  return (
    <article className="plan-card" data-plan={plan.id}>
      <h3>{plan.name}</h3>
      <p className="muted plan-card__summary">{plan.summary}</p>
      <p className="plan-card__price">
        <b>{plan.seats}</b>
        <span>Pricing on request</span>
      </p>
      <ul className="plan-card__list">
        {plan.features.map((feature) => (
          <li key={feature.text}>
            <span className="plan-check" aria-hidden="true">
              <CheckIcon />
            </span>
            <span>
              {feature.text}
              {feature.soon ? <InDevelopment /> : null}
            </span>
          </li>
        ))}
      </ul>
      {mode === "site" ? (
        <a className="btn btn--primary plan-card__cta" href="/login.html">
          Sign in to get started
        </a>
      ) : null}
    </article>
  );
}

function CompareCell({ value }: { value: CompareValue }) {
  if (value === true) {
    return (
      <span className="plan-check plan-check--on" aria-label="Included">
        <CheckIcon />
      </span>
    );
  }
  if (value === false) {
    return (
      <span className="plan-dash" aria-label="Not included">
        &mdash;
      </span>
    );
  }
  if (value === "soon") return <InDevelopment />;
  return <b>{value}</b>;
}

export function CompareTable() {
  return (
    <div className="card plan-table-card">
      <div className="table-wrap">
        <table className="table plan-compare">
          <thead>
            <tr>
              <th>Feature</th>
              {PLANS.map((plan) => (
                <th key={plan.id}>{plan.name}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {COMPARE.map(([label, values]) => (
              <tr key={label}>
                <td>{label}</td>
                {values.map((value, index) => (
                  <td key={PLANS[index].id} className="plan-compare__cell">
                    <CompareCell value={value} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function Chooser() {
  const [answers, setAnswers] = useState<ChoiceAnswers>({});
  const answered = QUESTIONS.every((question) => answers[question.id] !== undefined);

  return (
    <div className="card plan-chooser">
      <form className="plan-chooser__form" noValidate>
        {QUESTIONS.map((question) => (
          <fieldset key={question.id} className="plan-question">
            <legend>{question.label}</legend>
            <div className="plan-choices">
              {question.options.map((option) => (
                <label key={option.value} className="plan-choice">
                  <input
                    type="radio"
                    name={question.id}
                    value={option.value}
                    checked={answers[question.id] === option.value}
                    onChange={() => setAnswers((current) => ({ ...current, [question.id]: option.value }))}
                  />
                  <span>{option.text}</span>
                </label>
              ))}
            </div>
          </fieldset>
        ))}
      </form>
      <div className="plan-result" aria-live="polite">
        {answered ? (
          <Recommendation plan={recommend(answers)} />
        ) : (
          <p className="muted">Answer both questions to see which plan suits you.</p>
        )}
      </div>
    </div>
  );
}

function Recommendation({ plan }: { plan: Plan }) {
  return (
    <>
      <span className="pill pill--progress">Suggested plan</span>
      <h3>{plan.name}</h3>
      <p>{plan.reason}</p>
      {plan.id === "individual" ? null : (
        <p className="plan-result__note">
          Factor-wise analysis is in development. Until it is released, its documents are not yet produced.
        </p>
      )}
    </>
  );
}

/** The plans, the comparison and the chooser, in the order the previous page showed them. */
export function PlansSection({ mode = "site" }: PlansSectionProps) {
  return (
    <>
      <section className="plan-section">
        <div className="section-head">
          <span className="eyebrow">Plans</span>
          <h2>Three plans, one tender analysis process.</h2>
          <p className="lead">
            Every plan uses the same pre-tender and tender analysis. The plans differ in how many people can use the
            workspace and how far the analysis goes.
          </p>
        </div>
        <div className="plan-grid">
          {PLANS.map((plan) => (
            <PlanCard key={plan.id} plan={plan} mode={mode} />
          ))}
        </div>
        <p className="plan-note">
          Factor-wise analysis is on hold and is shown as in development. It is not yet available on any plan.
        </p>
      </section>
      <section className="plan-section">
        <div className="section-head">
          <span className="eyebrow">Compare</span>
          <h2>What each plan includes.</h2>
        </div>
        <CompareTable />
      </section>
      <section className="plan-section">
        <div className="section-head">
          <span className="eyebrow">Choose</span>
          <h2>Which plan suits you?</h2>
          <p className="lead">Answer two questions and we will suggest a plan and explain why.</p>
        </div>
        <Chooser />
      </section>
    </>
  );
}
