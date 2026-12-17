import { createContext, useContext, useState, useCallback, useEffect, useRef } from "react";
import { ArrowLeft } from "lucide-react";
import InfoShell from "@/components/InfoShell";
import LandmarkDetail from "@/components/LandmarkDetail";

const LandmarkDrawerContext = createContext({ openLandmark: () => {} });

export const useLandmarkDrawer = () => useContext(LandmarkDrawerContext);

// openLandmark(id, { onChanged, backLabel }): the landmark info page in the shared InfoShell over the current page.
export function LandmarkDrawerProvider({ children }) {
  const [landmarkId, setLandmarkId] = useState(null);
  const [open, setOpen] = useState(false);
  const [onChangedCb, setOnChangedCb] = useState(null);
  const [backLabel, setBackLabel] = useState(null);
  const skipBackRef = useRef(false);

  const openLandmark = useCallback((id, opts = {}) => {
    if (!id) return;
    setLandmarkId(id);
    setOnChangedCb(() => opts.onChanged || null);
    setBackLabel(opts.backLabel || null);
    setOpen(true);
  }, []);
  const close = useCallback(() => setOpen(false), []);
  const closeForNav = useCallback(() => { skipBackRef.current = true; setOpen(false); }, []);

  useEffect(() => {
    if (open) return;
    const t = setTimeout(() => setLandmarkId(null), 320);
    return () => clearTimeout(t);
  }, [open]);

  return (
    <LandmarkDrawerContext.Provider value={{ openLandmark }}>
      {children}
      <InfoShell open={open} onClose={close} title="Landmark details" testid="landmark-drawer" skipBackRef={skipBackRef}>
        {backLabel && (
          <button type="button" data-testid="info-shell-back" onClick={close}
            className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-body font-semibold text-muted-foreground hover:text-foreground">
            <ArrowLeft className="icon-md" /> {backLabel}
          </button>
        )}
        {landmarkId && <LandmarkDetail key={landmarkId} landmarkId={landmarkId} onClose={closeForNav} onChanged={() => onChangedCb?.()} />}
      </InfoShell>
    </LandmarkDrawerContext.Provider>
  );
}
