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
  const lateUtc = new Date().getUTCHours() >= 18;
  if (allDone || !lateUtc) return null;

  const dismissKey = `pg-streak-risk-dismissed:${data.date}`;
  if (dismissed || (() => { try { return localStorage.getItem(dismissKey) === "1"; } catch { return false; } })()) {
    return null;
  }

  const streak = data.streak?.count || 0;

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
          {streak > 0 ? `Your ${streak}-day streak is at risk!` : "Daily quests still open"}
        </p>
        <p className="font-nunito text-xs text-muted-foreground">
          Finish today's quests before midnight (UTC) to {streak > 0 ? "keep your streak alive" : "start a streak"}.
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          <Link
            to="/scan"
            data-testid="streak-risk-scan"
            className="flex items-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 font-fredoka text-xs font-semibold text-primary-foreground transition-transform hover:-translate-y-0.5"
          >
            Scan a ride <ArrowRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            to="/garage?tab=routes&new=1"
            data-testid="streak-risk-route"
            className="flex items-center gap-1.5 rounded-lg border-2 border-primary/40 px-3 py-1.5 font-fredoka text-xs font-semibold text-primary transition-transform hover:-translate-y-0.5"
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
