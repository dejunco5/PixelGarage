import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Target, ScanLine, ImagePlus, Palette, Flame, KeyRound, Route as RouteIcon,
  Milestone, Sparkles, Radio, MousePointerClick, Upload, Key, Check, Loader2,
  ChevronRight, RefreshCw,
} from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { QUESTS_REFRESH_EVENT } from "@/lib/quests";
import { markScrollTop } from "@/lib/scrollIntent";
import { Skeleton } from "@/components/Skeleton";

const ICONS = {
  ScanLine, ImagePlus, Palette, Flame, KeyRound, Route: RouteIcon, Milestone,
  Sparkles, Radio, MousePointerClick, Upload, Key, Target,
};

// Per-category accent so tiles are instantly scannable: scan = primary, route = secondary.
const ACCENT = {
  scan: {
    icon: "bg-primary/15 text-primary",
    iconDone: "bg-primary text-primary-foreground",
    rowDone: "border-primary/60 bg-primary/10",
    textDone: "text-primary decoration-primary/50",
  },
  route: {
    icon: "bg-secondary/15 text-secondary",
    iconDone: "bg-secondary text-secondary-foreground",
    rowDone: "border-secondary/60 bg-secondary/10",
    textDone: "text-secondary decoration-secondary/50",
  },
};

function QuestRow({ quest, interactive, onReroll, canReroll, rerolling }) {
  const navigate = useNavigate();
  const Icon = ICONS[quest.icon] || Target;
  const done = quest.done;
  const to = quest.cat === "scan" ? "/capture" : "/routes/new";
  const a = ACCENT[quest.cat] || ACCENT.scan;
  const Wrapper = interactive ? "button" : "div";
  const showReroll = interactive && onReroll && canReroll && !done && !quest.rerolled;
  return (
    <div className="flex items-center gap-2">
      <Wrapper
        {...(interactive ? { type: "button", onClick: () => { markScrollTop(); navigate(to); } } : {})}
        data-testid={`quest-row-${quest.cat}`}
        data-done={done ? "true" : "false"}
        className={`flex min-w-0 flex-1 items-center gap-3 rounded-xl border-2 px-3 py-2.5 text-left transition-all duration-150 ${
          done ? a.rowDone : "border-border bg-card"
        } ${interactive ? "hover:-translate-y-0.5" + (done ? "" : " hover:bg-muted") : ""}`}
      >
        <span
          className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
            done ? a.iconDone : a.icon
          }`}
        >
          {done ? <Check className="h-4 w-4" /> : <Icon className="h-4 w-4" />}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
            {quest.cat === "scan" ? "Scan quest" : "Route quest"}
          </span>
          <span
            className={`block font-fredoka text-sm font-semibold ${
              done ? `line-through ${a.textDone}` : "text-foreground"
            }`}
          >
            {quest.text}
          </span>
        </span>
        {interactive && !done && <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />}
      </Wrapper>
      {showReroll && (
        <button
          type="button"
          data-testid={`quest-reroll-${quest.cat}`}
          onClick={onReroll}
          disabled={rerolling}
          title="Swap this quest (once per day)"
          aria-label="Reroll this quest"
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-muted-foreground transition-transform duration-150 hover:-translate-y-0.5 hover:text-primary active:translate-y-0.5 active:border-b-2 disabled:opacity-50"
        >
          {rerolling ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
        </button>
      )}
    </div>
  );
}

export default function DailyQuests({ className = "", only }) {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [rerolling, setRerolling] = useState(false);

  const load = useCallback(() => {
    if (!user || user.is_guest) return;
    api
      .get("/quests/today")
      .then(({ data }) => setData(data))
      .catch(() => setData(false));
  }, [user]);

  useEffect(() => {
    load();
    window.addEventListener(QUESTS_REFRESH_EVENT, load);
    return () => window.removeEventListener(QUESTS_REFRESH_EVENT, load);
  }, [load]);

  const reroll = useCallback(async (cat) => {
    setRerolling(true);
    try {
      const { data: res } = await api.post("/quests/reroll", { cat });
      setData((d) => ({ ...(d || {}), quests: res.quests, reroll_used: res.reroll_used }));
      toast.success("Quest swapped!", { description: "Here's a fresh one to chase." });
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't reroll right now."));
    } finally {
      setRerolling(false);
    }
  }, []);

  if (!user || user.is_guest || data === false) return null;

  const allQuests = data?.quests || [];
  const quests = only ? allQuests.filter((q) => q.cat === only) : allQuests;
  const single = quests.length === 1;
  const allDone = quests.length > 0 && quests.every((q) => q.done);
  const streak = data?.streak?.count || 0;
  const canReroll = !only && !rerolling;
  const hasRerollable = !only && quests.some((q) => !q.done);
  const rerollUsed = quests.filter((q) => !q.done).every((q) => q.rerolled);

  const footer = allDone
    ? single
      ? "Done for today — a fresh quest drops tomorrow. Nice driving!"
      : "All done for today — fresh quests drop tomorrow. Nice driving!"
    : single
      ? "Complete it before midnight to keep your streak alive."
      : "Complete both before midnight to keep your streak alive.";

  return (
    <section data-testid="daily-quests" className={`card-cozy p-5 ${className}`}>
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/15 text-primary">
            <Target className="h-4 w-4" />
          </span>
          <h2 className="font-fredoka text-lg font-bold text-foreground">
            {single ? "Daily Quest" : "Daily Quests"}
          </h2>
        </div>
        {streak > 0 && (
          <span
            data-testid="quest-streak-chip"
            className="flex items-center gap-1 rounded-full border-2 border-primary/40 bg-primary/10 px-2.5 py-1 font-fredoka text-xs font-bold text-primary"
          >
            <Flame className="h-3.5 w-3.5" /> {streak} day{streak === 1 ? "" : "s"}
          </span>
        )}
      </div>

      {!data ? (
        <div className="flex flex-col gap-2.5" data-testid="daily-quests-loading">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="flex items-center gap-3 rounded-xl border-2 border-border bg-card px-3 py-3">
              <Skeleton className="h-9 w-9 shrink-0 rounded-xl" />
              <div className="min-w-0 flex-1">
                <Skeleton className="mb-2 h-3 w-20" />
                <Skeleton className="h-4 w-40" />
              </div>
              <Skeleton className="h-5 w-5 rounded-full" />
            </div>
          ))}
        </div>
      ) : (
        <div className="flex flex-col gap-2.5 stagger-children">
          {quests.map((q) => (
            <QuestRow
              key={q.cat}
              quest={q}
              interactive={!only}
              onReroll={() => reroll(q.cat)}
              canReroll={canReroll}
              rerolling={rerolling}
            />
          ))}
          <div className="mt-0.5 space-y-1">
            {hasRerollable && (
              <p data-testid="quest-reroll-hint" className="font-nunito text-[11px] leading-snug text-muted-foreground">
                {rerollUsed
                  ? "You've used today's rerolls. A fresh set drops tomorrow."
                  : "Stuck on a quest? Tap the swap icon to reroll it (once per quest each day)."}
              </p>
            )}
            <p data-testid="quest-footer" className="font-nunito text-[11px] leading-snug text-muted-foreground">
              {footer}
            </p>
          </div>
        </div>
      )}
    </section>
  );
}
