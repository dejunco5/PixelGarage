import { createContext, useCallback, useContext, useState } from "react";

// App-wide reaction store so the same vehicle/scene shown in multiple places
// (feed grid, Recent Scenes, Scene of the Week, popouts) all share one source
// of truth. Keyed by `${targetType}:${targetId}`. The server is already
// consistent — this just keeps every on-screen copy in sync without a refresh.
const ReactionsContext = createContext(null);

export function ReactionsProvider({ children }) {
  const [map, setMap] = useState({});

  const setReaction = useCallback((key, counts, mine) => {
    setMap((m) => ({ ...m, [key]: { counts, mine } }));
  }, []);

  return (
    <ReactionsContext.Provider value={{ map, setReaction }}>
      {children}
    </ReactionsContext.Provider>
  );
}

export function useReactionStore() {
  return useContext(ReactionsContext);
}

export const reactionKey = (targetType, targetId) => `${targetType}:${targetId}`;
