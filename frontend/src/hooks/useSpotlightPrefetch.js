import { useRef, useCallback, useEffect } from "react";
import api from "@/lib/api";

const HOVER_MS = 150;
const MAX_IN_FLIGHT = 2;

// Background-loads spotlight vehicle records (record only — no AI, no rate caps) at most once per
// page visit, ≤2 at a time. A preloaded record is used for one open; later opens load fresh.
export default function useSpotlightPrefetch() {
  const cache = useRef(new Map()); // id -> { status: "queued"|"pending"|"done"|"failed", data, promise }
  const queue = useRef([]);
  const inFlight = useRef(0);
  const timers = useRef(new Map());

  const pump = useCallback(() => {
    while (inFlight.current < MAX_IN_FLIGHT && queue.current.length) {
      const id = queue.current.shift();
      const entry = cache.current.get(id);
      if (!entry || entry.status !== "queued") continue;
      inFlight.current += 1;
      entry.status = "pending";
      entry.promise = api
        .get(`/public/scan/${id}`)
        .then(({ data }) => {
          entry.status = entry.taken ? "used" : "done";
          entry.data = data;
          return data;
        })
        .catch((e) => {
          entry.status = "failed";
          throw e;
        })
        .finally(() => {
          inFlight.current -= 1;
          pump();
        });
      entry.promise.catch(() => {});
    }
  }, []);

  const prefetch = useCallback(
    (id) => {
      if (!id || cache.current.has(id)) return;
      cache.current.set(id, { status: "queued" });
      queue.current.push(id);
      pump();
    },
    [pump]
  );

  const cancelTimer = useCallback((id) => {
    clearTimeout(timers.current.get(id));
    timers.current.delete(id);
  }, []);

  const startTimer = useCallback(
    (id) => {
      if (cache.current.has(id) || timers.current.has(id)) return;
      timers.current.set(id, setTimeout(() => { timers.current.delete(id); prefetch(id); }, HOVER_MS));
    },
    [prefetch]
  );

  useEffect(() => () => timers.current.forEach((t) => clearTimeout(t)), []);

  // Props for a spotlight tile: hover/focus ≥150 ms (mouse, pen, keyboard) or touch-down.
  const bind = useCallback(
    (id) => ({
      onPointerEnter: (e) => e.pointerType !== "touch" && startTimer(id),
      onPointerLeave: () => cancelTimer(id),
      onPointerDown: (e) => e.pointerType === "touch" && prefetch(id),
      onFocus: () => startTimer(id),
      onBlur: () => cancelTimer(id),
    }),
    [startTimer, cancelTimer, prefetch]
  );

  // What opening can reuse: the loaded record, the in-flight promise, or null (load normally).
  const take = useCallback((id) => {
    const entry = cache.current.get(id);
    if (!entry) return null;
    if (entry.status === "done") {
      entry.status = "used"; // shown once; reopening loads fresh (hearts/comments may have changed)
      return { data: entry.data };
    }
    if (entry.status === "used") return null;
    if (entry.status === "pending") {
      entry.taken = true;
      return { promise: entry.promise };
    }
    if (entry.status === "queued") {
      cache.current.delete(id);
      return null;
    }
    cache.current.delete(id); // failed: allow a fresh load (and a later preload)
    return null;
  }, []);

  const drop = useCallback((id) => cache.current.delete(id), []);

  return { bind, take, drop };
}
