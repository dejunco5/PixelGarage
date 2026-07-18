import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "leaflet/dist/leaflet.css";
import "@/index.css";
import App from "@/App";

// AdSense occasionally throws a benign async "No slot size for availableWidth=0"
// TagError when a responsive ad unit is measured while inside a hidden/zero-width
// container. It's harmless (the unit fills once visible) but bubbles to
// window.onerror and pops the CRA dev error overlay. Swallow just this one.
const isAdsenseNoise = (msg = "") =>
  /adsbygoogle/i.test(msg) && /No slot size for availableWidth/i.test(msg);
window.addEventListener(
  "error",
  (e) => {
    if (isAdsenseNoise(e?.message)) {
      e.stopImmediatePropagation();
      e.preventDefault();
    }
  },
  true
);
window.addEventListener("unhandledrejection", (e) => {
  if (isAdsenseNoise(e?.reason?.message || String(e?.reason || ""))) {
    e.stopImmediatePropagation();
    e.preventDefault();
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
root.render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </React.StrictMode>,
);
