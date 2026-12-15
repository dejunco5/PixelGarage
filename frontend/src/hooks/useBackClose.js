import { useEffect, useRef } from "react";

// Each open layer owns one history entry (numbered by depth), so phone/browser Back
// closes only the top layer. Closing another way pops the entry again.
const depthOf = (state) => state?.backLayer || 0;

// skipRef (optional): when .current is true at close time, leave history alone (content navigated away).
export default function useBackClose(open, onClose, skipRef) {
  const closeRef = useRef(onClose);
  closeRef.current = onClose;

  useEffect(() => {
    if (!open) return undefined;
    const depth = depthOf(window.history.state) + 1;
    window.history.pushState({ ...window.history.state, backLayer: depth }, "");
    let popped = false;
    const onPop = (e) => {
      if (depthOf(e.state) >= depth) return;
      popped = true;
      closeRef.current();
    };
    window.addEventListener("popstate", onPop);
    return () => {
      window.removeEventListener("popstate", onPop);
      // eslint-disable-next-line react-hooks/exhaustive-deps -- read at close time on purpose
      if (!popped && !skipRef?.current && depthOf(window.history.state) === depth) window.history.back();
    };
  }, [open, skipRef]);
}
