import { ApiErrorResponse, ApiSuccessResponse } from "../types/api";

const envBase = import.meta.env.VITE_API_BASE_URL?.trim();
const fallbackBase =
  typeof window !== "undefined" && window.location.hostname.endsWith(".vercel.app")
    ? "https://habit-tracker-1ixd.onrender.com/api/v1"
    : "/api/v1";
export const API_BASE_URL = (envBase || fallbackBase).replace(/\/+$/, "");

const ACCESS_STORAGE_KEY = "habitflow_access_token";
const REFRESH_STORAGE_KEY = "habitflow_refresh_token";

export class ApiClientError extends Error {
  status: number;
  errors: Record<string, string[] | string>;

  constructor(status: number, message: string, errors: Record<string, string[] | string> = {}) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.errors = errors;
  }
}

export function extractApiErrorMessage(err: unknown, fallback = "Action failed. Please try again."): string {
  if (err instanceof ApiClientError) {
    const firstFieldError = Object.values(err.errors ?? {}).flat()[0];
    return firstFieldError ? String(firstFieldError) : err.message;
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

let accessToken: string | null = null;
let refreshInFlight: Promise<string | null> | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

function getEffectiveAccessToken(): string | null {
  if (accessToken) return accessToken;
  try {
    return typeof sessionStorage !== "undefined" ? sessionStorage.getItem(ACCESS_STORAGE_KEY) : null;
  } catch {
    return null;
  }
}

async function refreshAccessToken(): Promise<string | null> {
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    try {
      const refresh = typeof sessionStorage !== "undefined" ? sessionStorage.getItem(REFRESH_STORAGE_KEY) : null;
      if (!refresh) return null;

      const resp = await fetch(`${API_BASE_URL}/auth/token/refresh/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ refresh }),
      });
      if (!resp.ok) {
        sessionStorage.removeItem(ACCESS_STORAGE_KEY);
        sessionStorage.removeItem(REFRESH_STORAGE_KEY);
        accessToken = null;
        window.dispatchEvent(new Event("habitflow:auth-expired"));
        return null;
      }
      const json = (await resp.json().catch(() => null)) as ApiSuccessResponse<{
        access?: string;
        refresh?: string;
      }> | null;
      const newAccess = json?.data?.access;
      if (!newAccess) return null;

      accessToken = newAccess;
      sessionStorage.setItem(ACCESS_STORAGE_KEY, newAccess);
      if (json?.data?.refresh) {
        sessionStorage.setItem(REFRESH_STORAGE_KEY, json.data.refresh);
      }
      return newAccess;
    } catch {
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  _retried = false,
): Promise<ApiSuccessResponse<T>> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getEffectiveAccessToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(0, "Network error — server may be waking up. Please try again.");
  }

  // Transparently refresh expired JWT once and retry
  const isAuthEndpoint = path.startsWith("/auth/login") || path.startsWith("/auth/token/refresh") || path.startsWith("/auth/register");
  if (response.status === 401 && !_retried && !isAuthEndpoint) {
    const newToken = await refreshAccessToken();
    if (newToken) {
      return apiRequest<T>(path, options, true);
    }
  }

  // Retry once on transient Render cold-start 502/503/504 for GET requests
  const method = (options.method ?? "GET").toUpperCase();
  if ([502, 503, 504].includes(response.status) && method === "GET" && !_retried) {
    await new Promise((r) => setTimeout(r, 2000));
    return apiRequest<T>(path, options, true);
  }

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const errPayload = payload as ApiErrorResponse | null;
    throw new ApiClientError(
      response.status,
      errPayload?.message ?? `Request failed (${response.status}).`,
      errPayload?.errors ?? {},
    );
  }

  return payload as ApiSuccessResponse<T>;
}
