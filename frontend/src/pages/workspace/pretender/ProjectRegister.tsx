/* Section 4: the question register. Each question with its answer, first source and status. */
import type { PreAnswer } from "../types";
import { FactPill } from "./pretenderLabels";

export function ProjectRegister({ answers }: { answers: PreAnswer[] }) {
  const found = answers.filter((answer) => answer.status === "found").length;

  return (
    <section className="panel">
      <div className="panel__head">
        <b>4. Question register</b>
        <span className="small muted">{`${found} of ${answers.length} found`}</span>
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Question</th>
              <th>Answer</th>
              <th>Source</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {answers.map((answer) => (
              <RegisterRow key={answer.question_id} answer={answer} />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function RegisterRow({ answer }: { answer: PreAnswer }) {
  const citation = answer.citations.at(0);
  return (
    <tr>
      <td className="small muted">{answer.question_id}</td>
      <td>{answer.question}</td>
      <td>
        {answer.status === "not_stated" || !answer.value ? (
          <span className="muted">Not stated in documents</span>
        ) : (
          <>
            {answer.value}
            {answer.changed_from ? (
              <div className="small muted">{`Changed by corrigendum from: ${answer.changed_from}`}</div>
            ) : null}
          </>
        )}
      </td>
      <td className="small">
        {citation ? `${citation.document}, p. ${citation.page}` : <span className="muted">-</span>}
      </td>
      <td>
        <FactPill status={answer.status} />
      </td>
    </tr>
  );
}
