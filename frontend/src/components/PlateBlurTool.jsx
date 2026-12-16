import { useRef, useState } from "react";
import { Eraser, Undo2 } from "lucide-react";

const clamp = (v) => Math.max(0, Math.min(1000, Math.round(v)));

// Drag over number plates to mark them for blurring. Boxes are [ymin, xmin, ymax, xmax] on a 0-1000 grid.
export default function PlateBlurTool({ src, boxes, onChange }) {
  const wrap = useRef(null);
  const [draft, setDraft] = useState(null);

  const point = (e) => {
    const r = wrap.current.getBoundingClientRect();
    return { x: clamp(((e.clientX - r.left) / r.width) * 1000), y: clamp(((e.clientY - r.top) / r.height) * 1000) };
  };
  const down = (e) => {
    e.preventDefault();
    wrap.current.setPointerCapture?.(e.pointerId);
    const p = point(e);
    setDraft({ a: p, b: p });
  };
  const move = (e) => draft && setDraft((d) => ({ ...d, b: point(e) }));
  const up = () => {
    if (!draft) return;
    const { a, b } = draft;
    const box = [Math.min(a.y, b.y), Math.min(a.x, b.x), Math.max(a.y, b.y), Math.max(a.x, b.x)];
    if (box[2] - box[0] > 8 && box[3] - box[1] > 8) onChange([...boxes, box]);
    setDraft(null);
  };

  const shown = draft
    ? [...boxes, [Math.min(draft.a.y, draft.b.y), Math.min(draft.a.x, draft.b.x), Math.max(draft.a.y, draft.b.y), Math.max(draft.a.x, draft.b.x)]]
    : boxes;

  return (
    <div data-testid="plate-blur-tool">
      <p className="mb-2 font-nunito text-body text-muted-foreground">
        Drag over any number plates to blur them. They're blurred when you save.
      </p>
      <div
        ref={wrap}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        className="relative touch-none select-none overflow-hidden rounded-xl border-2 border-border"
        style={{ cursor: "crosshair" }}
      >
        <img src={src} alt="Your vehicle" draggable={false} className="block w-full" />
        {shown.map(([y0, x0, y1, x1], i) => (
          <span
            key={i}
            className="absolute rounded-sm border-2 border-border bg-foreground/60 backdrop-blur-md"
            style={{ top: `${y0 / 10}%`, left: `${x0 / 10}%`, height: `${(y1 - y0) / 10}%`, width: `${(x1 - x0) / 10}%` }}
          />
        ))}
      </div>
      {boxes.length > 0 && (
        <div className="mt-2 flex items-center gap-4">
          <span data-testid="plate-blur-count" className="font-nunito text-detail text-muted-foreground">{boxes.length} area{boxes.length === 1 ? "" : "s"} marked</span>
          <button type="button" data-testid="plate-blur-undo" onClick={() => onChange(boxes.slice(0, -1))} className="flex items-center gap-1 font-fredoka text-detail font-semibold text-primary"><Undo2 className="icon-sm" /> Undo</button>
          <button type="button" data-testid="plate-blur-clear" onClick={() => onChange([])} className="flex items-center gap-1 font-fredoka text-detail font-semibold text-muted-foreground"><Eraser className="icon-sm" /> Clear</button>
        </div>
      )}
    </div>
  );
}
