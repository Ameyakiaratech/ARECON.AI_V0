/* Username and password form. Field names, labels, placeholders and ids match the legacy sign-in page. */
import type { FormEvent } from "react";

export interface LoginFormProps {
  username: string;
  password: string;
  submitting: boolean;
  onUsernameChange: (value: string) => void;
  onPasswordChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}

export function LoginForm({
  username,
  password,
  submitting,
  onUsernameChange,
  onPasswordChange,
  onSubmit,
}: LoginFormProps) {
  return (
    <form id="loginForm" noValidate onSubmit={onSubmit}>
      <div className="field">
        <label htmlFor="username">Username</label>
        <input
          className="input"
          id="username"
          name="username"
          autoComplete="username"
          required
          minLength={3}
          placeholder="your.name"
          value={username}
          onChange={(event) => onUsernameChange(event.target.value)}
        />
      </div>
      <div className="field">
        <label htmlFor="password">Password</label>
        <input
          className="input"
          id="password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
          placeholder="Enter your password"
          value={password}
          onChange={(event) => onPasswordChange(event.target.value)}
        />
      </div>
      <button
        className="btn btn--primary"
        id="loginButton"
        type="submit"
        style={{ width: "100%" }}
        disabled={submitting}
      >
        {submitting ? "Signing in..." : "Sign in"}
      </button>
    </form>
  );
}
