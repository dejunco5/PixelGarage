import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { EMPTY_COUNTS } from "@/lib/reactions";

// App-wide reaction store so the same vehicle/scene shown in multiple places
// (feed grid, Recent Scenes, Scene of the Week, popouts) all share one source
// of truth. Keyed by `${targetType}:${targetId}`. The server is already
// consistent — this just keeps every on-screen copy in sync without a refresh.
const ReactionsContext = createContext(null);

export function ReactionsProvider({ children }) {
  const [map, setMap] = useState({});
  const { user } = useAuth();
  const uid = user?.user_id || null;

  // A different account on this browser must never see the previous one's reactions.
  useEffect(() => {
    setMap({});
  }, [uid]);

  const setReaction = useCallback((key, counts, mine) => {
    setMap((m) => ({ ...m, [key]: { counts, mine } }));
  }, []);

  // Seed counts from a freshly-fetched list so every copy is already unified on
  // first paint. First-write-wins: never clobbers an existing entry (which may
  // hold a fresher user action or an earlier-loaded list's value).
  const seedReactions = useCallback((records, targetType = "vehicle") => {
    if (!records || !records.length) return;
    setMap((m) => {
      let changed = false;
      const next = { ...m };
      for (const r of records) {
        if (!r || !r.id) continue;
        const key = `${targetType}:${r.id}`;
        if (next[key]) continue;
        next[key] = { counts: r.reactions || EMPTY_COUNTS, mine: r.my_reaction || null };
        changed = true;
      }
      return changed ? next : m;
    });
  }, []);

  return (
    <ReactionsContext.Provider value={{ map, setReaction, seedReactions }}>
      {children}
    </ReactionsContext.Provider>
  );
}

export function useReactionStore() {
  return useContext(ReactionsContext);
}

export const reactionKey = (targetType, targetId) => `${targetType}:${targetId}`;
