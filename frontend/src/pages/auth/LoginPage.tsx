/* Sign-in page. Behaviour matches the legacy login.js: redirect when already signed in, expired notice,
   field validation, loading state while the request runs, and error restore. */
import { useEffect, useState, type FormEvent } from "react";
import { login } from "../../shared/api";
import { claimsOf, getToken } from "../../shared/session";
import { LoginForm } from "./LoginForm";

interface Notice {
  message: string;
  kind: "error" | "info";
}

const WORKSPACE_PATH = "/app.html";
const MIN_USERNAME_LENGTH = 3;
const EXPIRED_MESSAGE = "Your session has expired. Please sign in again.";
const MISSING_FIELDS_MESSAGE = "Enter your username and password.";
const FAILED_MESSAGE = "Sign-in failed.";

function isSignedIn(): boolean {
  const token = getToken();
  return token !== null && claimsOf(token) !== null;
}

function initialNotice(): Notice | null {
  const expired = new URLSearchParams(window.location.search).get("expired") === "1";
  return expired ? { message: EXPIRED_MESSAGE, kind: "info" } : null;
}

export function LoginPage() {
  const [signedIn] = useState(isSignedIn);
  const [notice, setNotice] = useState<Notice | null>(initialNotice);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (signedIn) window.location.replace(WORKSPACE_PATH);
  }, [signedIn]);

  if (signedIn) return null;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedUsername = username.trim();
    if (trimmedUsername.length < MIN_USERNAME_LENGTH || !password) {
      setNotice({ message: MISSING_FIELDS_MESSAGE, kind: "error" });
      return;
    }
    setSubmitting(true);
    try {
      await login(trimmedUsername, password);
      window.location.replace(WORKSPACE_PATH);
    } catch (error) {
      setNotice({
        message: error instanceof Error && error.message ? error.message : FAILED_MESSAGE,
        kind: "error",
      });
      setSubmitting(false);
    }
  }

  const noticeClassName = notice ? `notice notice--${notice.kind}` : "notice notice--error hidden";

  return (
    <div className="lg">
      <div className="lg__bg" aria-hidden="true">
        <span className="lg__blob lg__blob--1" />
        <span className="lg__blob lg__blob--2" />
        <span className="lg__blob lg__blob--3" />
      </div>

      <main className="lg__main">
        <a href="/index.html" className="lg__back">
          &larr; Back to home
        </a>

        <section className="lg__card" aria-labelledby="lg-title">
          <a href="/index.html" className="lg__logo" aria-label="ARECON AI home">
            <img src="/assets/img/arecon-logo.png" alt="ARECON AI" />
          </a>
          <span className="lg__eyebrow">Workspace</span>
          <h1 id="lg-title">Sign in</h1>
          <p className="lg__lead">Use the username and password issued by your administrator.</p>

          <div id="loginNotice" className={noticeClassName} role="alert">
            {notice?.message}
          </div>

          <LoginForm
            username={username}
            password={password}
            submitting={submitting}
            onUsernameChange={setUsername}
            onPasswordChange={setPassword}
            onSubmit={handleSubmit}
          />

          <p className="lg__note">Access is by invitation. Contact your administrator to get an account.</p>
        </section>

        <p className="lg__foot">Strictly confidential analysis platform</p>
      </main>
    </div>
  );
}
