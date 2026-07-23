import axios from "axios";
import { toast } from "sonner";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API,
  withCredentials: true,
});

// ---- TEMP DEV TOOL: force loading state to inspect skeletons app-wide ----
// Currently UNIVERSALLY ON: every non-auth GET is held ~2 min so all skeletons
// stay visible on every page/session. Turn OFF with ?forceLoading=0 (persists).
// Turn back ON with ?forceLoading=1. Auth/session calls are excluded so you stay
// logged in and pages still render. Remove this whole block when done testing.
const FORCE_LOADING_DEFAULT = true;
try {
  const p = new URLSearchParams(window.location.search);
  if (p.has("forceLoading")) {
    if (p.get("forceLoading") === "0") localStorage.setItem("pg-force-skeletons", "0");
    else localStorage.setItem("pg-force-skeletons", "1");
  }
} catch {
  /* ignore */
}
const forceSkeletons = () => {
  try {
    const v = localStorage.getItem("pg-force-skeletons");
    if (v === "0") return false;
    if (v === "1") return true;
    return FORCE_LOADING_DEFAULT;
  } catch {
    return FORCE_LOADING_DEFAULT;
  }
};
api.interceptors.request.use((config) => {
  const url = config.url || "";
  const isGet = (config.method || "get").toLowerCase() === "get";
  if (forceSkeletons() && isGet && !url.startsWith("/auth")) {
    return new Promise((resolve) => setTimeout(() => resolve(config), 120000));
  }
  return config;
});
// ---- END TEMP DEV TOOL ----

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
