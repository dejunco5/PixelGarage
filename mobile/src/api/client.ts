// Shared API client for the PixelGarage mobile app. Talks to the SAME FastAPI
// backend as the web app. Auth is token-based: the backend returns a raw
// session token for mobile (X-Client-Platform: mobile) which we keep in the
// device keychain and send as `Authorization: Bearer <token>`. Bearer requests
// are exempt from the web CSRF check on the server, so no CSRF handling here.

import { storage } from "@/src/utils/storage";

const ORIGIN = (process.env.EXPO_PUBLIC_BACKEND_URL || "").replace(/\/$/, "");
export const API = `${ORIGIN}/api`;

export const TOKEN_KEY = "pg_session_token";

// Stored media comes back as relative /api/media/... paths — absolutize them.
export function mediaUrl(value?: string | null): string | undefined {
  if (typeof value !== "string" || !value) return value ?? undefined;
  if (value.startsWith("/api/media/")) return `${ORIGIN}${value}`;
  return value;
}

let _token: string | null = null;

export async function loadToken(): Promise<string | null> {
  if (_token) return _token;
  _token = await storage.secureGet(TOKEN_KEY, null);
  return _token;
}

export async function setToken(token: string | null): Promise<void> {
  _token = token;
  if (token) await storage.secureSet(TOKEN_KEY, token);
  else await storage.secureRemove(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  detail: any;
  code?: string;
  constructor(status: number, detail: any) {
    super(formatApiError(detail));
    this.status = status;
    this.detail = detail;
    this.code = detail && typeof detail === "object" ? detail.code : undefined;
  }
}

export function formatApiError(detail: any): string {
  if (detail == null) return "Something went wrong. Please try again.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail.map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e))).filter(Boolean).join(" ");
  if (detail && typeof detail.msg === "string") return detail.msg;
  if (detail && typeof detail.message === "string") return detail.message;
  if (detail && typeof detail.detail !== "undefined") return formatApiError(detail.detail);
  return "Something went wrong. Please try again.";
}

type ReqOpts = {
  method?: string;
  body?: any;
  headers?: Record<string, string>;
  signal?: AbortSignal;
  // extra header values (used for the MFA pending challenge)
  extra?: Record<string, string>;
};

export async function apiFetch<T = any>(path: string, opts: ReqOpts = {}): Promise<T> {
  const token = await loadToken();
  const headers: Record<string, string> = {
    "X-Client-Platform": "mobile",
    ...(opts.headers || {}),
    ...(opts.extra || {}),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  let body: any = opts.body;
  if (body !== undefined && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const res = await fetch(`${API}${path}`, {
    method: opts.method || "GET",
    headers,
    body,
    signal: opts.signal,
  });
  const text = await res.text();
  let data: any = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!res.ok) {
    throw new ApiError(res.status, data && data.detail !== undefined ? data.detail : data);
  }
  return data as T;
}

export const api = {
  get: <T = any>(p: string, opts?: ReqOpts) => apiFetch<T>(p, { ...opts, method: "GET" }),
  post: <T = any>(p: string, body?: any, opts?: ReqOpts) => apiFetch<T>(p, { ...opts, method: "POST", body }),
  put: <T = any>(p: string, body?: any, opts?: ReqOpts) => apiFetch<T>(p, { ...opts, method: "PUT", body }),
  del: <T = any>(p: string, body?: any, opts?: ReqOpts) => apiFetch<T>(p, { ...opts, method: "DELETE", body }),
};
