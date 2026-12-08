/* Session token helpers. The token lives in sessionStorage, as before. Authorisation is enforced by the API. */

export const TOKEN_KEY = "arecon.session";

export interface SessionClaims {
  sub?: string;
  role?: string;
  iat?: number;
  exp?: number;
  [key: string]: unknown;
}

export function getToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string): void {
  try {
    sessionStorage.setItem(TOKEN_KEY, token);
  } catch {
    /* storage blocked */
  }
}

export function clearToken(): void {
  try {
    sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage blocked */
  }
}

/* Decodes the JWT payload for display only. Returns null when the token cannot be decoded. */
export function claimsOf(token: string): SessionClaims | null {
  try {
    let part = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    while (part.length % 4) part += "=";
    return JSON.parse(atob(part)) as SessionClaims;
  } catch {
    return null;
  }
}
