import { useState, useEffect, useCallback } from "react";
import { PartyPopper, Check, Trophy } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { QUESTS_REFRESH_EVENT } from "@/lib/quests";

// Themed multi-step scan challenge, shown only while a hunt-enabled holiday is
// active. Progress advances as matching vehicles are collected.
export default function HolidayHunt({ className = "" }) {
  const { user } = useAuth();
  const [hunt, setHunt] = useState(null);

  const load = useCallback(() => {
    if (!user || user.is_guest) return;
    api
      .get("/hunts/active")
      .then(({ data }) => setHunt(data.active || null))
      .catch(() => setHunt(null));
  }, [user]);

  useEffect(() => {
    load();
    window.addEventListener(QUESTS_REFRESH_EVENT, load);
    return () => window.removeEventListener(QUESTS_REFRESH_EVENT, load);
  }, [load]);

  if (!user || user.is_guest || !hunt) return null;

  const doneCount = hunt.steps.filter((s) => s.done).length;

  return (
    <section
      data-testid="holiday-hunt"
      className="rounded-2xl border-2 border-b-4 border-primary/50 bg-primary/5 p-5"
    >
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/15 text-primary">
            <PartyPopper className="h-4 w-4" />
          </span>
          <div>
            <h2 className="font-fredoka text-lg font-bold leading-tight text-foreground">
              {hunt.title}
            </h2>
            <p className="font-vt323 text-[11px] uppercase tracking-widest text-secondary">
              Holiday hunt · limited time
            </p>
          </div>
        </div>
        {hunt.completed ? (
          <span
            data-testid="holiday-hunt-complete-chip"
            className="flex items-center gap-1 rounded-full border-2 border-primary bg-primary px-2.5 py-1 font-fredoka text-xs font-bold text-primary-foreground"
          >
            <Trophy className="h-3.5 w-3.5" /> Complete!
          </span>
        ) : (
          <span className="font-fredoka text-xs font-bold text-muted-foreground">
            {doneCount}/{hunt.steps.length}
          </span>
        )}
      </div>

      <div className="flex flex-col gap-2.5">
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
              {s.done ? <Check className="h-4 w-4" /> : <PartyPopper className="h-4 w-4" />}
            </span>
            <span className="min-w-0 flex-1">
              <span
                className={`block font-fredoka text-sm font-semibold ${
                  s.done ? "text-primary line-through decoration-primary/50" : "text-foreground"
                }`}
              >
                {s.text}
              </span>
              {s.target > 1 && (
                <span className="block font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
                  {Math.min(s.progress, s.target)} / {s.target}
                </span>
              )}
            </span>
          </div>
        ))}
        <p className="mt-1 font-nunito text-xs text-muted-foreground">
          {hunt.completed
            ? "Hunt complete — you bagged the Holiday Hunter badge and bonus XP. Nicely hunted!"
            : "Scan & collect matching vehicles before the holiday ends to earn the Holiday Hunter badge + bonus XP."}
        </p>
      </div>
    </section>
  );
}
