import { PartyPopper, Check, Trophy } from "lucide-react";

// Presentational holiday-hunt card. `hunt` is fetched by the parent section so
// the section can decide its grid layout. Renders nothing without a hunt.
export default function HolidayHunt({ hunt }) {
  if (!hunt) return null;

  const doneCount = hunt.steps.filter((s) => s.done).length;

  return (
    <div
      data-testid="holiday-hunt"
      className="flex h-full flex-col rounded-2xl border-2 border-b-4 border-accent/50 bg-accent/5 p-5"
    >
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/15 text-accent">
            <PartyPopper className="icon-md" />
          </span>
          <div>
            <h3 className="font-fredoka text-section font-bold leading-tight text-foreground">
              {hunt.title}
            </h3>
            <p className="font-data text-fine text-accent">
              Holiday hunt · limited time
            </p>
          </div>
        </div>
        {hunt.completed ? (
          <span
            data-testid="holiday-hunt-complete-chip"
            className="flex items-center gap-1 rounded-full border-2 border-accent bg-accent px-2.5 py-1 font-fredoka text-detail font-bold text-accent-foreground"
          >
            <Trophy className="icon-sm" /> Complete!
          </span>
        ) : (
          <span className="font-fredoka text-detail font-bold text-muted-foreground">
            {doneCount}/{hunt.steps.length}
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col gap-2.5">
        {hunt.steps.map((s) => (
          <div
            key={s.id}
            data-testid={`hunt-step-${s.id}`}
            data-done={s.done ? "true" : "false"}
            className={`flex items-center gap-3 rounded-xl border-2 px-3 py-2.5 ${
              s.done ? "border-primary/60 bg-primary/10" : "border-border bg-card"
            }`}
          >
            <span
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                s.done ? "bg-primary text-primary-foreground" : "bg-primary/15 text-primary"
              }`}
            >
              {s.done ? <Check className="icon-md" /> : <PartyPopper className="icon-md" />}
            </span>
            <span className="min-w-0 flex-1">
              <span
                className={`block font-fredoka text-body font-semibold ${
                  s.done ? "text-primary line-through decoration-primary/50" : "text-foreground"
                }`}
              >
                {s.text}
              </span>
              {s.target > 1 && (
                <span className="block font-data text-fine text-muted-foreground">
                  {Math.min(s.progress, s.target)} / {s.target}
                </span>
              )}
            </span>
          </div>
        ))}
        <p className="mt-auto pt-1 font-nunito text-detail text-muted-foreground">
          {hunt.completed
            ? "Hunt complete — you bagged the Holiday Hunter badge and bonus XP. Nicely hunted!"
            : "Scan & collect matching vehicles before the holiday ends to earn the Holiday Hunter badge + bonus XP."}
        </p>
      </div>
    </div>
  );
}
