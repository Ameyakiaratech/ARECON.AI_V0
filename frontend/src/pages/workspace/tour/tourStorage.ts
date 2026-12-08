/* Tour state across visits. The automatic tour runs once per sign-in: the key uses the token's issue time (iat). */
import { claimsOf, getToken, type SessionClaims } from "../../../shared/session";

function currentClaims(): SessionClaims {
  const token = getToken();
  if (!token) return {};
  return claimsOf(token) ?? {};
}

export function currentRole(): string | undefined {
  return currentClaims().role;
}

function storageKey(): string {
  const { iat } = currentClaims();
  return `arecon.tour.done:${iat ? String(iat) : "anonymous"}`;
}

export function hasFinishedTour(): boolean {
  try {
    return sessionStorage.getItem(storageKey()) === "1";
  } catch {
    return false;
  }
}

export function markTourFinished(): void {
  try {
    sessionStorage.setItem(storageKey(), "1");
  } catch {
    /* Storage is unavailable: the tour may show again, which is acceptable. */
  }
}
