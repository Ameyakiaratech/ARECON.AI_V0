/* API client. Talks only to the public API under /api/v1 on the same origin.
   Behaviour matches the previous api.js: the same error messages, the same 401 redirect to the sign-in page. */
import { clearToken, claimsOf, getToken, setToken, type SessionClaims } from "./session";

export const API_BASE = "/api/v1";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status: number, code: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  /** JSON body. */
  body?: unknown;
  /** Multipart body (for example file uploads). */
  form?: FormData;
  /** Send without the session token (public endpoints). */
  auth?: boolean;
}

const NETWORK_MESSAGE = "Cannot reach the server. Check your connection and try again.";

async function errorFrom(response: Response): Promise<ApiError> {
  let message =
    response.status >= 500 || response.status === 404 || response.status === 405
      ? "The analysis service is not available on this server. Start the full application to continue."
      : `Request failed (${response.status})`;
  let code = `http_${response.status}`;
  try {
    const body = (await response.json()) as { error?: { message?: string; code?: string } };
    if (body?.error) {
      message = body.error.message || message;
      code = body.error.code || code;
    }
  } catch {
    /* not JSON */
  }
  return new ApiError(message, response.status, code);
}

async function send(path: string, options: RequestOptions = {}): Promise<Response> {
  const headers: Record<string, string> = {};
  const token = getToken();
  const useAuth = options.auth !== false;
  if (token && useAuth) headers.Authorization = `Bearer ${token}`;

  const init: RequestInit = { method: options.method ?? "GET", headers };
  if (options.form) {
    init.body = options.form;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(options.body);
  }

  let response: Response;
  try {
    response = await fetch(API_BASE + path, init);
  } catch {
    throw new ApiError(NETWORK_MESSAGE, 0, "network");
  }

  if (response.status === 401 && useAuth) {
    clearToken();
    if (!/login\.html$/.test(window.location.pathname)) {
      window.location.replace("/login.html?expired=1");
    }
    throw new ApiError("Your session has expired. Sign in again.", 401, "unauthorized");
  }
  if (!response.ok) throw await errorFrom(response);
  return response;
}

/** Calls the API and returns the parsed JSON body (null for 204 No Content). */
export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await send(path, options);
  if (response.status === 204) return null as T;
  return (await response.json()) as T;
}

/** Calls the API and returns the raw Response, for file downloads. */
export async function requestRaw(path: string, options: RequestOptions = {}): Promise<Response> {
  return send(path, options);
}

/** Signs in and stores the session token. Returns the decoded claims for display. */
export async function login(username: string, password: string): Promise<SessionClaims | null> {
  const form = new URLSearchParams();
  form.set("username", username);
  form.set("password", password);

  let response: Response;
  try {
    response = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form.toString(),
    });
  } catch {
    throw new ApiError(NETWORK_MESSAGE, 0, "network");
  }
  if (!response.ok) throw await errorFrom(response);

  const data = (await response.json()) as { access_token: string };
  setToken(data.access_token);
  return claimsOf(data.access_token);
}
