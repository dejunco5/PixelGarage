import axios from "axios";
import { toast } from "sonner";

const ORIGIN = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/$/, "");
const API = `${ORIGIN}/api`;

// Stored images (sprites, originals, avatars, event covers, share cards) come
// back from the API as relative /api/media/... paths once persisted to object
// storage (see backend/services/storage.py). In local dev the frontend and
// backend run on different ports, so a bare relative src resolves against the
// wrong origin — prefix it with the backend origin. Data URLs, absolute
// http(s) URLs, and empty values pass through unchanged.
export function mediaUrl(value) {
  if (typeof value !== "string" || !value.startsWith("/api/media/")) return value;
  return `${ORIGIN}${value}`;
}

const api = axios.create({
  baseURL: API,
  withCredentials: true,
});

// CSRF double-submit: echo the non-HttpOnly csrf_token cookie back in a header
// on state-changing requests. When the SPA runs on another host (preview) the
// cookie is unreadable, so fall back to the token the API returns in a header.
let _csrfFromApi = null;
function readCookie(name) {
  const m = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
  return m ? decodeURIComponent(m[1]) : null;
}
api.interceptors.request.use((config) => {
  const method = (config.method || "get").toLowerCase();
  if (["post", "put", "patch", "delete"].includes(method)) {
    const csrf = config._csrfRetried ? config.headers?.["X-CSRF-Token"] : readCookie("csrf_token") || _csrfFromApi;
    if (csrf) {
      config.headers = config.headers || {};
      config.headers["X-CSRF-Token"] = csrf;
    }
  }
  return config;
});

// Nudge demo/guest users toward signing up when they attempt a write (throttled).
let _lastDemoToast = 0;
api.interceptors.response.use(
  (r) => {
    const t = r.headers?.["x-csrf-token"];
    if (t) _csrfFromApi = t;
    return r;
  },
  async (err) => {
    const cfg = err.config;
    // A stale duplicate csrf_token cookie can disagree with the one the server reads: fetch the
    // server's copy (echoed by /auth/me) and retry the write once.
    if (err.response?.status === 403 && err.response?.data?.code === "csrf_failed" && cfg && !cfg._csrfRetried) {
      cfg._csrfRetried = true;
      try {
        await api.get("/auth/me");
        if (_csrfFromApi) {
          cfg.headers = { ...(cfg.headers || {}), "X-CSRF-Token": _csrfFromApi };
          return api.request(cfg);
        }
      } catch {
        /* fall through to the original error */
      }
    }
    if (err.response?.status === 403 && err.response?.data?.code === "demo_readonly") {
      const now = Date.now();
      if (now - _lastDemoToast > 2500) {
        _lastDemoToast = now;
        toast.info(err.response.data.detail || "Create a free account to do this.");
      }
    }
    return Promise.reject(err);
  }
);

export function formatApiError(detail) {
  if (detail == null) return "Something went wrong. Please try again.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail
      .map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e)))
      .filter(Boolean)
      .join(" ");
  if (detail && typeof detail.message === "string") return detail.message;
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
}

// A rejected user-text field returns a structured 400 (see backend
// services.ai.moderation_error): { code, field, message }. Pull it out so a
// form can show the reason inline on the offending field instead of a toast.
export function moderationReject(err) {
  const d = err?.response?.data?.detail;
  if (err?.response?.status === 400 && d && typeof d === "object" && d.field && d.message) {
    return { field: String(d.field), message: String(d.message) };
  }
  return null;
}

export { API };
export default api;
