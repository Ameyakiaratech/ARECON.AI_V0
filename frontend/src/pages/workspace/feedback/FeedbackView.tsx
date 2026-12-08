/* Feedback (#/feedback): a form for users to tell the team what works and what does not.
   The form validates its fields. Sending is not connected yet: CONTACT-style endpoint is null, so the form never
   claims that feedback was delivered. Set FEEDBACK_ENDPOINT to a real route to enable submission. */
import { useState, type FormEvent } from "react";
import { ViewHeader } from "../shared/ViewHeader";
import { useWorkspaceUser } from "../user";

/** Set to the feedback route once the API has one. While null, submission reports that it is not connected. */
const FEEDBACK_ENDPOINT: string | null = null;

const CATEGORIES = ["Bug or error", "Something is confusing", "Feature request", "Speed or performance", "Other"] as const;
const MIN_MESSAGE = 15;
const MAX_MESSAGE = 2000;

type Status = { kind: "idle" } | { kind: "error"; message: string } | { kind: "unavailable" } | { kind: "sent" };

export function FeedbackView() {
  const user = useWorkspaceUser();
  const [category, setCategory] = useState<string>(CATEGORIES[0]);
  const [rating, setRating] = useState(0);
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [contactMe, setContactMe] = useState(false);
  const [status, setStatus] = useState<Status>({ kind: "idle" });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedSubject = subject.trim();
    const trimmedMessage = message.trim();
    if (!trimmedSubject) return setStatus({ kind: "error", message: "Add a short subject for your feedback." });
    if (trimmedMessage.length < MIN_MESSAGE) {
      return setStatus({ kind: "error", message: `Tell us a little more: at least ${MIN_MESSAGE} characters.` });
    }
    if (FEEDBACK_ENDPOINT === null) return setStatus({ kind: "unavailable" });
    setStatus({ kind: "sent" });
  }

  function reset() {
    setCategory(CATEGORIES[0]);
    setRating(0);
    setSubject("");
    setMessage("");
    setContactMe(false);
    setStatus({ kind: "idle" });
  }

  return (
    <>
      <ViewHeader
        eyebrow="Support"
        title="Send feedback"
        lead="Tell the team what works, what is confusing and what you need. Every message is read by a person."
      />

      <div className="wsh-feedback">
        <form className="panel wsh-feedback__form" onSubmit={handleSubmit} noValidate>
          <div className="field">
            <label htmlFor="fb-category">Type of feedback</label>
            <select id="fb-category" className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
              {CATEGORIES.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>

          <fieldset className="wsh-rating">
            <legend>How well is the workspace working for you?</legend>
            <div className="wsh-rating__stars">
              {[1, 2, 3, 4, 5].map((value) => (
                <button
                  key={value}
                  type="button"
                  className={`wsh-star${value <= rating ? " is-on" : ""}`}
                  aria-label={`${value} out of 5`}
                  aria-pressed={value === rating}
                  onClick={() => setRating(value)}
                >
                  ★
                </button>
              ))}
              <span className="small muted">{rating ? `${rating} of 5` : "Optional"}</span>
            </div>
          </fieldset>

          <div className="field">
            <label htmlFor="fb-subject">Subject</label>
            <input
              id="fb-subject"
              className="input"
              maxLength={120}
              placeholder="A short summary"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
            />
          </div>

          <div className="field">
            <label htmlFor="fb-message">Details</label>
            <textarea
              id="fb-message"
              className="input"
              rows={7}
              maxLength={MAX_MESSAGE}
              placeholder="What were you trying to do, what happened, and what would help?"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
            />
            <span className="small muted">{`${message.length} / ${MAX_MESSAGE}`}</span>
          </div>

          <label className="wsh-check">
            <input type="checkbox" checked={contactMe} onChange={(e) => setContactMe(e.target.checked)} />
            <span>It is fine to contact me about this feedback</span>
          </label>

          {status.kind === "error" ? (
            <div className="notice notice--error" role="alert">
              {status.message}
            </div>
          ) : null}
          {status.kind === "unavailable" ? (
            <div className="notice notice--info" role="status">
              Sending feedback is not connected yet, so this message has not been sent. Please try again later.
            </div>
          ) : null}
          {status.kind === "sent" ? (
            <div className="notice notice--info" role="status">
              Thank you. Your feedback has been sent.
            </div>
          ) : null}

          <div className="wsh-feedback__actions">
            <button className="btn btn--primary" type="submit">
              Send feedback
            </button>
            <button className="btn btn--ghost" type="button" onClick={reset}>
              Clear
            </button>
          </div>
        </form>

        <aside className="panel wsh-feedback__aside">
          <h2 className="wsh-h2">Signed in as</h2>
          <p className="small muted">{`${user.sub || "Unknown user"} (${user.role})`}</p>
          <h2 className="wsh-h2" style={{ marginTop: 18 }}>What helps most</h2>
          <ul className="wsh-tips">
            <li>The page you were on and what you clicked.</li>
            <li>The tender or project name, so we can find the record.</li>
            <li>What you expected to happen, and what happened instead.</li>
          </ul>
        </aside>
      </div>
    </>
  );
}
