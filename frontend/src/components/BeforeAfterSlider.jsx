import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

// Draggable before/after reveal. `before` (photo) covers from the left up to the
// handle; `after` (sprite) shows underneath on the right. Starts on the photo
// side so users slide left to reveal their sprite.
export function BeforeAfterSlider({
  before,
  after,
  beforeLabel = "Photo",
  afterLabel = "Sprite",
  beforeAlt = "photo",
  afterAlt = "sprite",
  beforeTestid,
  afterTestid,
  className = "",
  initial = 82,
}) {
  const ref = useRef(null);
  const dragging = useRef(false);
  const [pos, setPos] = useState(100);
  const [hinting, setHinting] = useState(false);

  // Entrance hint: start fully on the photo, then peel to `initial` so the
  // handle + a sliver of sprite become visible (skipped for reduced motion).
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      setPos(initial);
      return;
    }
    setHinting(true);
    const t1 = setTimeout(() => setPos(initial), 350);
    const t2 = setTimeout(() => setHinting(false), 1250);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  }, [initial]);

  const setFromClientX = (clientX) => {
    const el = ref.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const p = ((clientX - rect.left) / rect.width) * 100;
    setPos(Math.max(0, Math.min(100, p)));
  };

  const onPointerDown = (e) => {
    setHinting(false);
    dragging.current = true;
    ref.current?.setPointerCapture?.(e.pointerId);
    setFromClientX(e.clientX);
  };
  const onPointerMove = (e) => {
    if (dragging.current) setFromClientX(e.clientX);
  };
  const endDrag = () => {
    dragging.current = false;
  };

  const onKeyDown = (e) => {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      setHinting(false);
      e.preventDefault();
      setPos((p) => Math.max(0, Math.min(100, p + (e.key === "ArrowLeft" ? -5 : 5))));
    }
  };

  const trans = hinting ? "80ms" : "0ms";

  return (
    <div
      ref={ref}
      data-testid="before-after-slider"
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={endDrag}
      onPointerCancel={endDrag}
      className={`relative w-full cursor-ew-resize touch-none select-none overflow-hidden rounded-2xl border-2 border-border bg-muted ${className}`}
      style={{ transition: hinting ? "none" : undefined }}
    >
      {/* After (sprite) — base layer, full width */}
      <img
        src={after}
        alt={afterAlt}
        data-testid={afterTestid}
        draggable={false}
        className="block h-[300px] w-full bg-muted object-contain sm:h-[420px]"
      />
      {/* Before (photo) — overlay clipped to the handle position */}
      <div
        className="absolute inset-0"
        style={{ clipPath: `inset(0 ${100 - pos}% 0 0)`, transition: `clip-path ${trans} linear` }}
      >
        <img
          src={before}
          alt={beforeAlt}
          data-testid={beforeTestid}
          draggable={false}
          className="block h-[300px] w-full bg-muted object-contain sm:h-[420px]"
        />
      </div>

      {/* Labels */}
      <span className="pointer-events-none absolute left-3 top-3 rounded-full bg-black/55 px-2.5 py-1 font-vt323 text-xs uppercase tracking-widest text-white backdrop-blur-sm">
        {beforeLabel}
      </span>
      <span className="pointer-events-none absolute right-3 top-3 rounded-full bg-black/55 px-2.5 py-1 font-vt323 text-xs uppercase tracking-widest text-white backdrop-blur-sm">
        {afterLabel}
      </span>

      {/* Divider + handle */}
      <div
        className="pointer-events-none absolute inset-y-0"
        style={{ left: `${pos}%`, transition: `left ${trans} linear` }}
      >
        <div className="absolute inset-y-0 -left-px w-0.5 bg-white shadow-[0_0_8px_rgba(0,0,0,0.5)]" />
        <button
          type="button"
          tabIndex={0}
          role="slider"
          aria-label="Reveal sprite"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.round(pos)}
          onKeyDown={onKeyDown}
          data-testid="before-after-handle"
          className="pointer-events-auto absolute top-1/2 -translate-x-1/2 -translate-y-1/2 flex h-10 w-10 cursor-ew-resize items-center justify-center rounded-full border-2 border-white bg-primary text-primary-foreground shadow-lg outline-none ring-primary/40 focus-visible:ring-4"
        >
          <ChevronLeft className="h-4 w-4 -mr-1" />
          <ChevronRight className="h-4 w-4 -ml-1" />
        </button>
      </div>
    </div>
  );
}

export default BeforeAfterSlider;
