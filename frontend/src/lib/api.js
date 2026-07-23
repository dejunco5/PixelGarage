import axios from "axios";
import { toast } from "sonner";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API,
  withCredentials: true,
});

// ---- DEV TOOL: artificial loading delay to preview skeletons + entrance anims ----
// Currently UNIVERSALLY ON (default 2000ms): every non-auth GET is delayed so you
// see the skeleton then the staggered fade-in on every page/session. Override per
// browser with ?loadingDelay=<ms> (persists). Turn OFF with ?loadingDelay=0.
// Auth/session calls are excluded so you stay logged in. Remove/zero this when done.
const DEFAULT_LOADING_DELAY = 2000;
try {
  const p = new URLSearchParams(window.location.search);
  if (p.has("loadingDelay")) {
    const ms = parseInt(p.get("loadingDelay"), 10);
    if (!ms || ms <= 0) localStorage.setItem("pg-loading-delay", "0");
    else localStorage.setItem("pg-loading-delay", String(Math.min(ms, 15000)));
  }
} catch {
  /* ignore */
}
const loadingDelayMs = () => {
  try {
    const v = localStorage.getItem("pg-loading-delay");
    if (v === null) return DEFAULT_LOADING_DELAY;
    return parseInt(v, 10) || 0;
  } catch {
    return DEFAULT_LOADING_DELAY;
  }
};
api.interceptors.request.use((config) => {
  const url = config.url || "";
  const isGet = (config.method || "get").toLowerCase() === "get";
  const d = loadingDelayMs();
  if (d > 0 && isGet && !url.startsWith("/auth")) {
    return new Promise((resolve) => setTimeout(() => resolve(config), d));
  }
  return config;
});
// ---- END DEV TOOL ----

// Nudge demo/guest users toward signing up when they attempt a write (throttled).
let _lastDemoToast = 0;
api.interceptors.response.use(
  (r) => r,
  (err) => {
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
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
}

export { API };
export default api;
