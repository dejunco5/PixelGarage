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
      className="mb-6 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-accent/50 bg-accent/10 px-4 py-3"
    >
      <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-accent text-accent-foreground">
        <AlarmClock className="icon-lg" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="font-fredoka text-body font-bold text-foreground">
          {atRisk.length ? "Keep your streaks alive" : "Daily quests still open"}
        </p>
        {atRisk.length ? (
          <ul data-testid="streak-risk-list" className="mt-0.5 space-y-0.5 font-nunito text-detail text-muted-foreground">
            {atRisk.map((k) => <li key={k} data-testid={`streak-risk-item-${k}`}>{lines[k]}</li>)}
          </ul>
        ) : (
          <p className="font-nunito text-detail text-muted-foreground">Finish today's quests before midnight to start a streak.</p>
        )}
        <div className="mt-2 flex flex-wrap gap-2">
          <Link
            to="/capture"
            data-testid="streak-risk-scan"
            className="btn-primary-cozy btn-sm"
          >
            Scan a ride <ArrowRight className="icon-sm" />
          </Link>
          <Link
            to="/routes/new"
            data-testid="streak-risk-route"
            className="btn-ghost-cozy btn-sm"
          >
            Add a route <ArrowRight className="icon-sm" />
          </Link>
        </div>
      </div>
      <button
        data-testid="streak-risk-dismiss"
        onClick={dismiss}
        title="Dismiss"
        className="btn-ghost-cozy btn-icon-sm"
      >
        <X className="icon-md" />
      </button>
    </div>
  );
}
