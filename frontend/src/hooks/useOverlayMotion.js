import { useCallback, useEffect, useRef } from "react";

const EASE = "cubic-bezier(0.2, 0.8, 0.2, 1)";
const NO_DRAG = "input, textarea, select, [role='slider'], [data-no-swipe-close]";

const reducedMotion = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

// Clip-path inset that frames the tapped card's on-screen rectangle.
const insetFor = (r) =>
  `inset(${Math.max(0, r.top)}px ${Math.max(0, window.innerWidth - r.right)}px ${Math.max(
    0,
    window.innerHeight - r.bottom
  )}px ${Math.max(0, r.left)}px round 20px)`;

// Zoom-from-card open/close + swipe-down-to-close for a full-screen overlay.
export default function useOverlayMotion(originRect, onClose) {
  const ref = useRef(null);
  const closing = useRef(false);
  const zoom = Boolean(originRect) && !reducedMotion();

  useEffect(() => {
    const el = ref.current;
    if (!el || !zoom) return;
    el.style.clipPath = insetFor(originRect);
    const id = requestAnimationFrame(() =>
      requestAnimationFrame(() => {
        el.style.transition = `clip-path 340ms ${EASE}`;
        el.style.clipPath = "inset(0px 0px 0px 0px round 0px)";
      })
    );
    const done = () => {
      if (closing.current) return;
      el.style.clipPath = "";
      el.style.transition = "";
    };
    el.addEventListener("transitionend", done, { once: true });
    return () => cancelAnimationFrame(id);
    // Run once on open.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const finish = useCallback(
    (styles, ms) => {
      const el = ref.current;
      if (!el || closing.current) return;
      closing.current = true;
      el.style.transition = `clip-path ${ms}ms ${EASE}, transform ${ms}ms ${EASE}, opacity ${ms}ms ease-out`;
      Object.assign(el.style, styles);
      setTimeout(onClose, ms);
    },
    [onClose]
  );

  const close = useCallback(() => {
    const el = ref.current;
    if (!el) return onClose();
    if (zoom) {
      el.style.clipPath = "inset(0px 0px 0px 0px round 0px)";
      void el.offsetWidth;
      finish({ clipPath: insetFor(originRect), opacity: "0.4" }, 280);
    } else finish({ opacity: "0" }, 160);
  }, [zoom, originRect, finish, onClose]);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    let y0 = null, x0 = 0, t0 = 0, dy = 0, active = false, decided = false;
    const reset = () => { y0 = null; active = false; decided = false; dy = 0; };

    const onStart = (e) => {
      if (closing.current || e.touches.length !== 1 || el.scrollTop > 0) return;
      if (e.target.closest?.(NO_DRAG)) return;
      y0 = e.touches[0].clientY;
      x0 = e.touches[0].clientX;
      t0 = performance.now();
    };
    const onMove = (e) => {
      if (y0 == null) return;
      const ddy = e.touches[0].clientY - y0;
      const ddx = e.touches[0].clientX - x0;
      if (!decided) {
        if (Math.abs(ddy) < 8 && Math.abs(ddx) < 8) return;
        decided = true;
        active = ddy > 0 && ddy > Math.abs(ddx) && el.scrollTop <= 0;
        if (!active) return reset();
        el.style.transition = "none";
      }
      if (!active) return;
      e.preventDefault();
      dy = Math.max(0, ddy);
      el.style.transform = `translateY(${dy}px)`;
      el.style.opacity = String(1 - Math.min(dy / 600, 0.5));
    };
    const onEnd = () => {
      if (!active) return reset();
      const speed = dy / Math.max(1, performance.now() - t0);
      if (dy > 110 || (speed > 0.6 && dy > 50)) {
        finish({ transform: `translateY(${window.innerHeight}px)`, opacity: "0" }, 220);
      } else {
        el.style.transition = `transform 200ms ${EASE}, opacity 200ms ease-out`;
        el.style.transform = "";
        el.style.opacity = "";
      }
      reset();
    };

    el.addEventListener("touchstart", onStart, { passive: true });
    el.addEventListener("touchmove", onMove, { passive: false });
    el.addEventListener("touchend", onEnd);
    el.addEventListener("touchcancel", onEnd);
    return () => {
      el.removeEventListener("touchstart", onStart);
      el.removeEventListener("touchmove", onMove);
      el.removeEventListener("touchend", onEnd);
      el.removeEventListener("touchcancel", onEnd);
    };
  }, [finish]);

  return { ref, close };
}
