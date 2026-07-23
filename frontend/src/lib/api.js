import axios from "axios";
import { toast } from "sonner";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API,
  withCredentials: true,
});

// ---- DEV TOOL: artificial loading delay to preview skeletons + entrance anims ----
// OFF by default. Enable per-browser with ?loadingDelay=2500 (milliseconds, persists),
// so every non-auth GET is delayed that long — you'll see the skeleton, then watch the
// staggered fade-in as real content arrives. Turn off with ?loadingDelay=0.
try {
  const p = new URLSearchParams(window.location.search);
  if (p.has("loadingDelay")) {
    const ms = parseInt(p.get("loadingDelay"), 10);
    if (!ms || ms <= 0) localStorage.removeItem("pg-loading-delay");
    else localStorage.setItem("pg-loading-delay", String(Math.min(ms, 15000)));
  }
} catch {
  /* ignore */
}
const loadingDelayMs = () => {
  try {
    return parseInt(localStorage.getItem("pg-loading-delay") || "0", 10) || 0;
  } catch {
    return 0;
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
