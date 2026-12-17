import { useState, useEffect, useRef } from "react";
import { RefreshCw } from "lucide-react";

const THRESHOLD = 70;
const MAX = 120;

// Global mobile pull-to-refresh: pull down from the top of any page to reload.
export default function PullToRefresh() {
  const [pull, setPull] = useState(0);
  const [refreshing, setRefreshing] = useState(false);
  const startY = useRef(null);
  const active = useRef(false);
  const dist = useRef(0);
  const busy = useRef(false);
  const released = useRef(true);

  useEffect(() => {
    const onStart = (e) => {
      if (busy.current) return;
      if (window.scrollY > 0) return;
      if (e.target.closest?.(".leaflet-container, [data-no-ptr]")) return;
      // Never pull-to-refresh while a drawer/dialog is open (their own scroll
      // areas must not chain to the page behind them).
      if (
        document.querySelector(
          '[data-vaul-drawer],[role="dialog"][data-state="open"],[role="alertdialog"][data-state="open"]'
        )
      )
        return;
      startY.current = e.touches[0].clientY;
      active.current = false;
      dist.current = 0;
      released.current = false;
    };

    const onMove = (e) => {
      if (startY.current == null || busy.current) return;
      const dy = e.touches[0].clientY - startY.current;
      if (dy > 0 && window.scrollY <= 0) {
        active.current = true;
        if (e.cancelable) e.preventDefault();
        const p = Math.min(dy * 0.5, MAX);
        dist.current = p;
        setPull(p);
      } else if (dy <= 0) {
        startY.current = null;
        active.current = false;
        dist.current = 0;
        setPull(0);
      }
    };

    const onEnd = () => {
      if (startY.current == null) return;
      released.current = true;
      const triggered = active.current && dist.current >= THRESHOLD;
      startY.current = null;
      active.current = false;
      if (triggered) {
        busy.current = true;
        setRefreshing(true);
        setPull(THRESHOLD);
        setTimeout(() => window.location.reload(), 300);
      } else {
        dist.current = 0;
        setPull(0);
      }
    };

    window.addEventListener("touchstart", onStart, { passive: true });
    window.addEventListener("touchmove", onMove, { passive: false });
    window.addEventListener("touchend", onEnd, { passive: true });
    window.addEventListener("touchcancel", onEnd, { passive: true });
    return () => {
      window.removeEventListener("touchstart", onStart);
      window.removeEventListener("touchmove", onMove);
      window.removeEventListener("touchend", onEnd);
      window.removeEventListener("touchcancel", onEnd);
    };
  }, []);

  const visible = pull > 0 || refreshing;
  const rotation = refreshing ? 0 : (pull / THRESHOLD) * 270;
  const ready = pull >= THRESHOLD;

  return (
    <div
      data-testid="pull-to-refresh"
      aria-hidden={!visible}
      className="pointer-events-none fixed inset-x-0 top-0 z-[60] flex justify-center"
      style={{
        transform: `translateY(${visible ? Math.max(pull - 24, 12) : -48}px)`,
        opacity: visible ? 1 : 0,
        transition: released.current ? "transform 220ms ease, opacity 220ms ease" : "none",
      }}
    >
      <span
        className="flex h-10 w-10 items-center justify-center rounded-full border-2 border-border bg-card text-foreground shadow-md"
        style={{
          transform: `scale(${ready || refreshing ? 1 : 0.85})`,
          transition: "transform 120ms ease",
        }}
      >
        <RefreshCw
          className={`icon-lg ${refreshing ? "animate-spin" : ""}`}
          style={refreshing ? undefined : { transform: `rotate(${rotation}deg)` }}
        />
      </span>
    </div>
  );
}
