/* One answer in the reviewer table: question, status pill, answer with its first source, and the review actions. */
import type { ReviewAnswer } from "../types";
import { isReviewed } from "./answerRules";

interface AnswerRowProps {
  answer: ReviewAnswer;
  onConfirm: () => void;
  onCorrect: () => void;
  onToggleExcluded: () => void;
}

export function AnswerRow({ answer, onConfirm, onCorrect, onToggleExcluded }: AnswerRowProps) {
  const citation = answer.citations.at(0);

  return (
    <tr style={answer.excluded ? { opacity: 0.5 } : undefined}>
      <td className="small muted" style={{ whiteSpace: "nowrap" }}>
        {answer.question_id}
      </td>
      <td>
        {answer.question}
        {answer.flag_reason ? (
          <div className="small muted" style={{ marginTop: 4 }}>{answer.flag_reason}</div>
        ) : null}
      </td>
      <td>
        <AnswerPill answer={answer} />
        {answer.excluded ? (
          <div className="small muted" style={{ marginTop: 6 }}>Excluded</div>
        ) : null}
      </td>
      <td>
        {answer.status === "not_found" ? (
          <span style={{ color: "var(--danger)", fontStyle: "italic" }}>Not found in tender documents</span>
        ) : (
          answer.value ?? ""
        )}
        {citation ? (
          <div className="small muted" style={{ marginTop: 6, paddingLeft: 8, borderLeft: "2px solid var(--accent)" }}>
            {`${citation.document_name}, p. ${citation.page}`}
          </div>
        ) : null}
      </td>
      <td className="num">
        <div className="row" style={{ justifyContent: "flex-end", gap: 6 }}>
          <button className="btn btn--ghost btn--sm" type="button" onClick={onConfirm}>
            Confirm
          </button>
          <button className="btn btn--ghost btn--sm" type="button" onClick={onCorrect}>
            Correct
          </button>
          <button className="btn btn--ghost btn--sm" type="button" onClick={onToggleExcluded}>
            {answer.excluded ? "Include" : "Exclude"}
          </button>
        </div>
      </td>
    </tr>
  );
}

function AnswerPill({ answer }: { answer: ReviewAnswer }) {
  if (answer.status === "not_found") return <span className="pill pill--not_found">Not found</span>;
  if (isReviewed(answer)) return <span className="pill pill--reviewed">Reviewed</span>;
  return <span className="pill pill--verified">Verified</span>;
}
