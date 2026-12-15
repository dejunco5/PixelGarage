import { useState } from "react";
import { Flame, ScanLine } from "lucide-react";

const ITEMS = [
  { key: "spotting", label: "Spotting streak", Icon: ScanLine, counts: "Collect at least one vehicle each day (photo-only scans don't count)." },
  { key: "quest", label: "Quest streak", Icon: Flame, counts: "Finish both daily quests each day." },
];

function StreakChip({ item, current, open, onOpen, onClose }) {
  const { key, label, Icon } = item;
  return (
    <div>
      <button
        type="button"
        data-testid={`home-streak-${key}`}
        aria-expanded={open}
        aria-describedby={open ? `home-streak-${key}-detail` : undefined}
        onClick={(e) => { e.stopPropagation(); onOpen(); }}
        onKeyDown={(e) => { e.stopPropagation(); if (e.key === "Escape") onClose(); }}
        onFocus={onOpen}
        onBlur={onClose}
        className="btn-pill-cozy flex items-center gap-1.5 px-3 py-1.5 text-xs"
      >
        <Icon className="h-3.5 w-3.5 text-primary" />
        <span className="font-semibold">{label}</span>
        <span data-testid={`home-streak-${key}-value`} className="font-bold">{current > 0 ? current : "Start a streak"}</span>
      </button>
    </div>
  );
}

export default function HeroStreaks({ spotting, spottingBest, quest, questBest }) {
  const [open, setOpen] = useState(null);
  const values = { spotting: [spotting, spottingBest], quest: [quest, questBest] };
  const shown = ITEMS.find((it) => it.key === open);
  const best = shown ? values[shown.key][1] : 0;
  return (
    <div data-testid="home-streaks" className="mt-4">
      <div className="flex flex-wrap gap-2">
        {ITEMS.map((it) => (
          <StreakChip key={it.key} item={it} current={values[it.key][0]}
            open={open === it.key} onOpen={() => setOpen(it.key)} onClose={() => setOpen((o) => (o === it.key ? null : o))} />
        ))}
      </div>
      {shown && (
        <div
          id={`home-streak-${shown.key}-detail`}
          role="tooltip"
          data-testid={`home-streak-${shown.key}-detail`}
          className="mt-2 w-fit max-w-sm rounded-xl border-2 border-border bg-card px-3 py-2"
        >
          <p className="font-fredoka text-sm font-bold text-foreground">{shown.label} · best: {best} {best === 1 ? "day" : "days"}</p>
          <p className="font-nunito text-xs text-muted-foreground">{shown.counts}</p>
        </div>
      )}
    </div>
  );
}
