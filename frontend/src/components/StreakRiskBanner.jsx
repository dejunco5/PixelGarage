import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { AlarmClock, X, ArrowRight } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

export default function StreakRiskBanner() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    if (!user || user.is_guest) return;
    api.get("/quests/today").then(({ data }) => setData(data)).catch(() => {});
  }, [user]);

  if (!user || user.is_guest || !data) return null;

  const allDone = data.quests?.length > 0 && data.quests.every((q) => q.done);
  const atRisk = data.at_risk || [];
  const late = new Date().getHours() >= 18;
  if ((allDone && !atRisk.length) || !late) return null;

  const dismissKey = `pg-streak-risk-dismissed:${data.date}`;
  if (dismissed || (() => { try { return localStorage.getItem(dismissKey) === "1"; } catch { return false; } })()) {
    return null;
  }

  const lines = {
    spotting: `Collect a vehicle before midnight to keep your ${data.spotting_streak?.current || 0}-day spotting streak.`,
    quest: `Finish both daily quests before midnight to keep your ${data.quest_streak_current || 0}-day quest streak.`,
  };

  const dismiss = () => {
    setDismissed(true);
    try { localStorage.setItem(dismissKey, "1"); } catch { /* ignore */ }
  };

  return (
    <div
      data-testid="streak-risk-banner"
      className="mb-6 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-primary/50 bg-primary/10 px-4 py-3"
    >
      <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground">
        <AlarmClock className="h-5 w-5" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="font-fredoka text-sm font-bold text-foreground">
          {atRisk.length ? "Keep your streaks alive" : "Daily quests still open"}
        </p>
        {atRisk.length ? (
          <ul data-testid="streak-risk-list" className="mt-0.5 space-y-0.5 font-nunito text-xs text-muted-foreground">
            {atRisk.map((k) => <li key={k} data-testid={`streak-risk-item-${k}`}>{lines[k]}</li>)}
          </ul>
        ) : (
          <p className="font-nunito text-xs text-muted-foreground">Finish today's quests before midnight to start a streak.</p>
        )}
        <div className="mt-2 flex flex-wrap gap-2">
          <Link
            to="/capture"
            data-testid="streak-risk-scan"
            className="btn-primary-cozy flex items-center gap-1.5 px-3 py-1.5 text-xs"
          >
            Scan a ride <ArrowRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            to="/routes/new"
            data-testid="streak-risk-route"
            className="btn-ghost-cozy flex items-center gap-1.5 px-3 py-1.5 text-xs"
          >
            Log a route <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
      <button
        data-testid="streak-risk-dismiss"
        onClick={dismiss}
        title="Dismiss"
        className="shrink-0 rounded-lg p-1 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}
