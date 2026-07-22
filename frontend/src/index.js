import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "leaflet/dist/leaflet.css";
import "@/index.css";
import App from "@/App";
import { applyTestBranding } from "@/lib/appEnv";

// Swap in the distinct TEST-build icon/title when running in preview/dev.
applyTestBranding();

// Silence two benign, dev-only errors that otherwise pop the CRA/WDS error
// overlay: (1) AdSense's async "No slot size for availableWidth=0" TagError, and
// (2) the harmless "ResizeObserver loop completed with undelivered notifications"
// that Radix/Vaul can emit during layout. Neither is a real bug and neither
// occurs in production builds.
const isBenignError = (msg = "") =>
  (/adsbygoogle/i.test(msg) && /No slot size for availableWidth/i.test(msg)) ||
  /ResizeObserver loop (completed with undelivered notifications|limit exceeded)/i.test(msg);

const hideDevOverlay = () => {
  const ids = ["webpack-dev-server-client-overlay", "webpack-dev-server-client-overlay-div"];
  ids.forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.style.display = "none";
  });
};

window.addEventListener(
  "error",
  (e) => {
    if (isBenignError(e?.message)) {
      e.stopImmediatePropagation();
      e.preventDefault();
      // The WDS overlay renders on the next tick; hide it once it appears.
      setTimeout(hideDevOverlay, 0);
    }
  },
  true
);
window.addEventListener("unhandledrejection", (e) => {
  if (isBenignError(e?.reason?.message || String(e?.reason || ""))) {
    e.stopImmediatePropagation();
    e.preventDefault();
    setTimeout(hideDevOverlay, 0);
  }
});

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      refetchOnWindowFocus: false,
    },
  },
});

const root = ReactDOM.createRoot(document.getElementById("root"));
// NOTE: React.StrictMode is intentionally NOT used. react-leaflet mounts a
// Leaflet map imperatively, and StrictMode's dev-only double-invoke (mount →
// unmount → remount) leaves the map container in a half-torn-down state,
// throwing "Map container is being reused" / "appendChild of undefined" and
// leaving blank maps. StrictMode is a no-op in production, so this only affects
// the dev preview; dropping it makes preview behave like production.
root.render(
  <QueryClientProvider client={queryClient}>
    <App />
  </QueryClientProvider>,
);
