/* Correction dialog. The corrected value must cite an existing source, and the API checks the quote against that passage. */
import { useState } from "react";
import { createPortal } from "react-dom";
import { toast } from "../../../shared/toast";
import { messageOf } from "../shared/errors";
import type { ReviewAnswer } from "../types";
import { saveAnswerCorrection } from "./tenderApi";

interface CorrectionDialogProps {
  tenderId: string;
  answer: ReviewAnswer;
  onClose: () => void;
  onSaved: () => void;
}

export function CorrectionDialog({ tenderId, answer, onClose, onSaved }: CorrectionDialogProps) {
  const source = answer.citations.at(0);
  const [value, setValue] = useState(answer.value ?? "");
  const [quote, setQuote] = useState(source?.quote ?? "");

  async function handleSave(): Promise<void> {
    const trimmedValue = value.trim();
    const trimmedQuote = quote.trim();
    if (!trimmedValue || !source) {
      toast("A value and an existing source are required.", "error");
      return;
    }
    try {
      await saveAnswerCorrection(tenderId, answer.question_id, {
        value: trimmedValue,
        citations: [{ chunk_id: source.chunk_id, page: source.page, quote: trimmedQuote }],
      });
      onClose();
      toast("Correction saved and checked.", "ok");
      onSaved();
    } catch (error) {
      toast(messageOf(error), "error");
    }
  }

  const citing = source ? `${source.document_name}, p. ${source.page}` : "the original source";

  return createPortal(
    <div
      className="panel"
      role="dialog"
      aria-modal="true"
      aria-label={`Correct answer ${answer.question_id}`}
      style={{
        position: "fixed",
        right: 24,
        bottom: 24,
        width: "min(480px, calc(100vw - 48px))",
        zIndex: 90,
        boxShadow: "var(--shadow-lg)",
      }}
    >
      <div className="between" style={{ marginBottom: 14 }}>
        <b>{`Correct ${answer.question_id}`}</b>
        <button className="btn btn--ghost btn--sm" type="button" onClick={onClose}>
          Close
        </button>
      </div>
      <div className="small muted" style={{ marginBottom: 14 }}>{answer.question}</div>
      <div className="field">
        <label htmlFor="corrValue">Corrected value</label>
        <input className="input" id="corrValue" value={value} onChange={(event) => setValue(event.target.value)} />
      </div>
      <div className="field">
        <label htmlFor="corrQuote">Exact quote from the source (at least 8 characters)</label>
        <textarea
          className="input"
          id="corrQuote"
          rows={3}
          style={{ height: "auto", padding: 12 }}
          value={quote}
          onChange={(event) => setQuote(event.target.value)}
        />
      </div>
      <div className="small muted" style={{ marginBottom: 14 }}>
        {`Citing ${citing}. The quote must appear in that passage.`}
      </div>
      <div className="row" style={{ justifyContent: "flex-end" }}>
        <button className="btn btn--primary" type="button" onClick={() => void handleSave()}>
          Save correction
        </button>
      </div>
    </div>,
    document.body,
  );
}
