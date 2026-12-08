/* Answers panel for reviewers: filters, search, and confirm, correct or exclude for each answer. Shows at most 400 rows. */
import { useState } from "react";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import type { AnswerReviewBody, ReviewAnswer } from "../types";
import { AnswerRow } from "./AnswerRow";
import { ANSWER_FILTERS, countAwaitingReview, matchesFilter, matchesText, type AnswerFilter } from "./answerRules";
import { CorrectionDialog } from "./CorrectionDialog";
import { saveAnswerReview } from "./tenderApi";

const MAX_ROWS = 400;

interface AnswersPanelProps {
  tenderId: string;
  answers: ReviewAnswer[];
  onChanged: () => void;
}

export function AnswersPanel({ tenderId, answers, onChanged }: AnswersPanelProps) {
  const [filter, setFilter] = useState<AnswerFilter>("all");
  const [text, setText] = useState("");
  const [correcting, setCorrecting] = useState<ReviewAnswer | null>(null);

  const shown = answers
    .filter((answer) => matchesFilter(answer, filter) && matchesText(answer, text))
    .slice(0, MAX_ROWS);

  async function save(answer: ReviewAnswer, body: AnswerReviewBody): Promise<void> {
    try {
      await saveAnswerReview(tenderId, answer.question_id, body);
      toast(`Saved ${answer.question_id}.`, "ok");
      onChanged();
    } catch (error) {
      toast(messageOf(error), "error");
    }
  }

  return (
    <section className="panel" id="answersPanel">
      <div className="panel__head">
        <div>
          <b>Answers</b>
          <div className="small muted">
            {`${answers.length} questions · ${countAwaitingReview(answers)} awaiting review`}
          </div>
        </div>
        <div className="row">
          <select
            className="select"
            id="filterStatus"
            style={{ height: 38, width: "auto" }}
            value={filter}
            onChange={(event) => setFilter(event.target.value as AnswerFilter)}
          >
            {ANSWER_FILTERS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <input
            className="input"
            id="filterText"
            placeholder="Search"
            style={{ height: 38, width: 220 }}
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
        </div>
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Question</th>
              <th>Status</th>
              <th>Answer and source</th>
              <th></th>
            </tr>
          </thead>
          <tbody id="answerRows">
            {shown.length > 0 ? (
              shown.map((answer) => (
                <AnswerRow
                  key={answer.question_id}
                  answer={answer}
                  onConfirm={() => void save(answer, { confirmed: true })}
                  onCorrect={() => setCorrecting(answer)}
                  onToggleExcluded={() => void save(answer, { excluded: !answer.excluded })}
                />
              ))
            ) : (
              <tr>
                <td colSpan={5} className="empty">
                  No answers match these filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {correcting ? (
        <CorrectionDialog
          tenderId={tenderId}
          answer={correcting}
          onClose={() => setCorrecting(null)}
          onSaved={() => {
            setCorrecting(null);
            onChanged();
          }}
        />
      ) : null}
    </section>
  );
}
