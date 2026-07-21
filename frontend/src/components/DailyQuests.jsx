import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import {
  Target, ScanLine, ImagePlus, Palette, Flame, KeyRound, Route as RouteIcon,
  Milestone, Sparkles, Radio, MousePointerClick, Upload, Key, Check, Loader2,
  ChevronRight,
} from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { QUESTS_REFRESH_EVENT } from "@/lib/quests";
import { markScrollTop } from "@/lib/scrollIntent";
import RetroLoader from "@/components/RetroLoader";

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

function QuestRow({ quest, interactive }) {
  const navigate = useNavigate();
  const Icon = ICONS[quest.icon] || Target;
  const done = quest.done;
  const to = quest.cat === "scan" ? "/scan" : "/garage?tab=routes&new=1";
  const a = ACCENT[quest.cat] || ACCENT.scan;
  const Wrapper = interactive ? "button" : "div";
  return (
    <Wrapper
      {...(interactive ? { type: "button", onClick: () => { markScrollTop(); navigate(to); } } : {})}
      data-testid={`quest-row-${quest.cat}`}
      data-done={done ? "true" : "false"}
      className={`flex w-full items-center gap-3 rounded-xl border-2 px-3 py-2.5 text-left transition-all duration-150 ${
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
  );
}

export default function DailyQuests({ className = "", only }) {
  const { user } = useAuth();
  const [data, setData] = useState(null);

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

  if (!user || user.is_guest || data === false) return null;

  const allQuests = data?.quests || [];
  const quests = only ? allQuests.filter((q) => q.cat === only) : allQuests;
  const single = quests.length === 1;
  const allDone = quests.length > 0 && quests.every((q) => q.done);
  const streak = data?.streak?.count || 0;

  const footer = allDone
    ? single
      ? "Done for today — a fresh quest drops tomorrow. Nice driving!"
      : "All done for today — fresh quests drop tomorrow. Nice driving!"
    : single
      ? "Complete it before midnight (UTC) to keep your streak alive."
      : "Complete both before midnight (UTC) to keep your streak alive.";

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
        <div className="flex h-24 items-center justify-center">
          <RetroLoader size="sm" />
        </div>
      ) : (
        <div className="flex flex-col gap-2.5">
          {quests.map((q) => (
            <QuestRow key={q.cat} quest={q} interactive={!only} />
          ))}
          <p data-testid="quest-footer" className="mt-1 font-nunito text-xs text-muted-foreground">
            {footer}
          </p>
        </div>
      )}
    </section>
  );
}
