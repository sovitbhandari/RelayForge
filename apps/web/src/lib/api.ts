import type { ApiError } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

const ORG_KEY = "rf.org";

let accessToken: string | null = null;

export function getAccessToken(): string | null {
  return accessToken;
}

export function getOrganizationId(): string | null {
  return sessionStorage.getItem(ORG_KEY);
}

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function setOrganizationId(organizationId: string | null) {
  if (organizationId) {
    sessionStorage.setItem(ORG_KEY, organizationId);
  } else {
    sessionStorage.removeItem(ORG_KEY);
  }
}

export function clearSession() {
  accessToken = null;
  sessionStorage.removeItem(ORG_KEY);
  sessionStorage.removeItem("rf.access");
  sessionStorage.removeItem("rf.refresh");
}

function readCookie(name: string): string | null {
  const prefix = `${name}=`;
  const match = document.cookie.split("; ").find((part) => part.startsWith(prefix));
  return match ? decodeURIComponent(match.slice(prefix.length)) : null;
}

export class RequestError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function parseError(response: Response): Promise<RequestError> {
  try {
    const body = (await response.json()) as ApiError;
    return new RequestError(response.status, body.error.code, body.error.message);
  } catch {
    return new RequestError(response.status, "unknown", "Request failed.");
  }
}

async function refreshAccessToken(): Promise<string | null> {
  const csrf = readCookie("rf_csrf");
  if (!csrf) {
    return null;
  }
  const response = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": csrf,
      "X-Auth-Mode": "cookie",
    },
    body: JSON.stringify({}),
  });
  if (!response.ok) {
    clearSession();
    return null;
  }
  const tokens = (await response.json()) as { access_token: string };
  setAccessToken(tokens.access_token);
  return tokens.access_token;
}

export async function restoreSession(): Promise<boolean> {
  if (accessToken) {
    return true;
  }
  return (await refreshAccessToken()) !== null;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  const organizationId = getOrganizationId();
  if (organizationId) {
    headers.set("X-Organization-Id", organizationId);
  }

  const response = await fetch(`${API_BASE}${path}`, { ...init, headers, credentials: "include" });
  if (response.status === 401 && retry) {
    const next = await refreshAccessToken();
    if (next) {
      return apiFetch<T>(path, init, false);
    }
  }
  if (!response.ok) {
    throw await parseError(response);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function loginRequest(email: string, password: string): Promise<void> {
  const response = await fetch(`${API_BASE}/api/v1/auth/login`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", "X-Auth-Mode": "cookie" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  const tokens = (await response.json()) as { access_token: string };
  setAccessToken(tokens.access_token);
}

export async function logoutRequest(): Promise<void> {
  const csrf = readCookie("rf_csrf");
  await fetch(`${API_BASE}/api/v1/auth/logout`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
    },
    body: JSON.stringify({}),
  }).catch(() => undefined);
  clearSession();
}

export { API_BASE };
