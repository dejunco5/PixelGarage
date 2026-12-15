import { useEffect, useRef, useState } from "react";
import { Flame, ScanLine } from "lucide-react";

const ITEMS = [
  { key: "spotting", label: "Spotting streak", Icon: ScanLine, counts: "Collect at least one vehicle each day. Photo-only scans don't count." },
  { key: "quest", label: "Quest streak", Icon: Flame, counts: "Finish both daily quests each day." },
];
const days = (n) => `${n} ${n === 1 ? "day" : "days"}`;

function StreakChip({ item, current, open, onToggle, onClose }) {
  const { key, label, Icon } = item;
  return (
    <button
      type="button"
      data-testid={`home-streak-${key}`}
      aria-expanded={open}
      aria-describedby={open ? `home-streak-${key}-detail` : undefined}
      onClick={(e) => { e.stopPropagation(); onToggle(); }}
      onKeyDown={(e) => { e.stopPropagation(); if (e.key === "Escape") onClose(); }}
      onBlur={onClose}
      className="btn-pill-cozy gap-2 px-3 py-1.5 text-xs"
    >
      <Icon className="h-3.5 w-3.5 text-primary" />
      {current > 0 ? (
        <>
          <span className="font-nunito font-semibold text-muted-foreground">{label}</span>
          <span data-testid={`home-streak-${key}-value`} className="font-bold text-foreground">{days(current)}</span>
        </>
      ) : (
        <span data-testid={`home-streak-${key}-value`} className="font-nunito font-semibold text-muted-foreground">
          Start a {label.toLowerCase()}
        </span>
      )}
    </button>
  );
}

export default function HeroStreaks({ spotting, spottingBest, quest, questBest }) {
  const [open, setOpen] = useState(null);
  const box = useRef(null);
  // Tap/click outside closes (touch browsers don't always move focus, so blur alone isn't enough).
  useEffect(() => {
    if (!open) return undefined;
    const away = (e) => { if (!box.current?.contains(e.target)) setOpen(null); };
    document.addEventListener("pointerdown", away);
    return () => document.removeEventListener("pointerdown", away);
  }, [open]);
  const values = { spotting: [spotting, spottingBest], quest: [quest, questBest] };
  const shown = ITEMS.find((it) => it.key === open);
  return (
    <div ref={box} data-testid="home-streaks" className="mt-4">
      <div className="flex flex-wrap gap-2">
        {ITEMS.map((it) => (
          <StreakChip key={it.key} item={it} current={values[it.key][0]}
            open={open === it.key} onToggle={() => setOpen((o) => (o === it.key ? null : it.key))}
            onClose={() => setOpen((o) => (o === it.key ? null : o))} />
        ))}
      </div>
      {shown && (
        <div
          id={`home-streak-${shown.key}-detail`}
          role="tooltip"
          data-testid={`home-streak-${shown.key}-detail`}
          className="mt-2 w-fit max-w-sm rounded-xl border-2 border-border bg-card px-3 py-2"
        >
          <p className="font-fredoka text-sm font-bold text-foreground">Best {shown.label.toLowerCase()}: {days(values[shown.key][1])}</p>
          <p className="font-nunito text-xs text-muted-foreground">{shown.counts}</p>
        </div>
      )}
    </div>
  );
}
