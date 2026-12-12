import { useState } from "react";
import { toast } from "sonner";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { REACTIONS, EMPTY_COUNTS } from "@/lib/reactions";
import { playSfx } from "@/lib/sfx";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";

// Compact reaction bar for community vehicle & route cards. Sits in the card
// footer only (never over the vehicle image or route minimap). Stops click
// propagation so it never triggers the card's flip/navigate.
//
// Reads/writes an app-wide reaction store keyed by `${targetType}:${targetId}`
// so every on-screen copy of the same record (feed, Recent Scenes, Scene of
// the Week, popouts) stays in sync after a react. Falls back to the initial
// props until a store entry exists. `onChange` still fires for local consumers.
// ownerId: the post owner — owners see counts read-only (no self-reactions).
export default function ReactionBar({ targetType, targetId, counts, myReaction, testidPrefix, onChange, ownerId }) {
  const { user } = useAuth();
  const isGuest = user?.is_guest;
  const isOwn = Boolean(ownerId && user?.user_id && ownerId === user.user_id && !isGuest);
  const { promptSignup } = useSignupPrompt();
  const store = useReactionStore();
  const [busy, setBusy] = useState(false);
  const [pop, setPop] = useState(null);

  const key = reactionKey(targetType, targetId);
  const entry = store?.map[key];
  const stateCounts = entry ? entry.counts : counts || EMPTY_COUNTS;
  const stateMine = entry ? entry.mine : myReaction || null;

  const react = async (e, rkey) => {
    e.stopPropagation();
    if (isOwn) return;
    if (isGuest) {
      promptSignup("Create a free account to react to community posts.");
      return;
    }
    if (busy) return;
    setBusy(true);
    try {
      const { data } = await api.post("/community/react", {
        target_type: targetType,
        target_id: targetId,
        reaction: rkey,
      });
      store?.setReaction(key, data.counts, data.my_reaction);
      onChange?.(data.counts, data.my_reaction);
      if (data.my_reaction === rkey) {
        setPop(rkey);
        playSfx("react");
        setTimeout(() => setPop(null), 420);
      }
    } catch (err) {
      const d = err.response?.data?.detail;
      toast.error(typeof d === "string" ? d : "Couldn't save your reaction. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    // onClick here only stops propagation to a parent card's own click
    // handler (e.g. card-flip); the actual interactive targets are the
    // reaction buttons rendered inside, which already have their own
    // keyboard support (jsx-a11y/click-events-have-key-events and
    // no-static-element-interactions disabled for this file in
    // eslint.config.js).
    <div
      data-testid={`${testidPrefix}-reactions`}
      onClick={(e) => e.stopPropagation()}
      className="flex items-center gap-1.5"
    >
      {REACTIONS.map((r) => {
        const active = stateMine === r.key;
        const n = stateCounts?.[r.key] || 0;
        return (
          <button
            key={r.key}
            data-testid={`${testidPrefix}-react-${r.key}`}
            onClick={(e) => react(e, r.key)}
            disabled={busy || isOwn}
            aria-pressed={active}
            title={isOwn ? `${r.label} — reactions from others appear here` : isGuest ? "Sign in to react" : r.label}
            className={`flex items-center gap-1 rounded-full border-2 px-2.5 py-1.5 font-fredoka text-xs transition-transform ${isOwn ? "cursor-default" : "hover:-translate-y-0.5 active:scale-95 disabled:opacity-60"} ${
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
