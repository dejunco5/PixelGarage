import { useState, useEffect } from "react";
import { toast } from "sonner";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { REACTIONS, EMPTY_COUNTS } from "@/lib/reactions";
import { playSfx } from "@/lib/sfx";

// Compact reaction bar for community vehicle & route cards. Sits in the card
// footer only (never over the vehicle image or route minimap). Stops click
// propagation so it never triggers the card's flip/navigate. Optionally lifts
// state via `onChange` so sibling bars (e.g. card + popout) stay in sync.
export default function ReactionBar({ targetType, targetId, counts, myReaction, testidPrefix, onChange }) {
  const { user } = useAuth();
  const isGuest = user?.is_guest;
  const [state, setState] = useState({
    counts: counts || EMPTY_COUNTS,
    mine: myReaction || null,
  });
  const [busy, setBusy] = useState(false);
  const [pop, setPop] = useState(null);

  // Re-sync when the controlled props change (keeps card + popout bars aligned).
  useEffect(() => {
    setState((prev) => {
      const nextCounts = counts || EMPTY_COUNTS;
      const nextMine = myReaction || null;
      if (JSON.stringify(prev.counts) === JSON.stringify(nextCounts) && prev.mine === nextMine) {
        return prev;
      }
      return { counts: nextCounts, mine: nextMine };
    });
  }, [counts, myReaction]);

  const react = async (e, key) => {
    e.stopPropagation();
    if (isGuest) {
      toast.info("Create a free account to react to community posts.");
      return;
    }
    if (busy) return;
    setBusy(true);
    try {
      const { data } = await api.post("/community/react", {
        target_type: targetType,
        target_id: targetId,
        reaction: key,
      });
      setState({ counts: data.counts, mine: data.my_reaction });
      onChange?.(data.counts, data.my_reaction);
      if (data.my_reaction === key) {
        setPop(key);
        playSfx("react");
        setTimeout(() => setPop(null), 420);
      }
    } catch {
      toast.error("Couldn't save your reaction. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      data-testid={`${testidPrefix}-reactions`}
      onClick={(e) => e.stopPropagation()}
      className="flex items-center gap-1.5"
    >
      {REACTIONS.map((r) => {
        const active = state.mine === r.key;
        const n = state.counts?.[r.key] || 0;
        return (
          <button
            key={r.key}
            data-testid={`${testidPrefix}-react-${r.key}`}
            onClick={(e) => react(e, r.key)}
            disabled={busy}
            aria-pressed={active}
            title={isGuest ? "Sign in to react" : r.label}
            className={`flex items-center gap-1 rounded-full border-2 px-2 py-0.5 font-fredoka text-xs transition-transform hover:-translate-y-0.5 active:scale-95 disabled:opacity-60 ${
              active
                ? "border-primary bg-primary/15 text-primary"
                : "border-border bg-card text-muted-foreground hover:text-foreground"
            }`}
          >
            <r.Icon className={`h-3.5 w-3.5 ${active ? "fill-primary/20" : ""} ${pop === r.key ? "animate-react-pop" : ""}`} />
            {n > 0 && <span className="font-vt323 leading-none">{n}</span>}
          </button>
        );
      })}
    </div>
  );
}
