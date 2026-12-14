import { ApiErrorResponse, ApiSuccessResponse } from "../types/api";

const envBase = import.meta.env.VITE_API_BASE_URL?.trim();
const fallbackBase =
  typeof window !== "undefined" && window.location.hostname.endsWith(".vercel.app")
    ? "https://habit-tracker-1ixd.onrender.com/api/v1"
    : "/api/v1";
export const API_BASE_URL = (envBase || fallbackBase).replace(/\/+$/, "");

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

let accessToken: string | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<ApiSuccessResponse<T>> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const errPayload = payload as ApiErrorResponse | null;
    throw new ApiClientError(
      response.status,
      errPayload?.message ?? "Request failed.",
      errPayload?.errors ?? {},
    );
  }

  return payload as ApiSuccessResponse<T>;
}
