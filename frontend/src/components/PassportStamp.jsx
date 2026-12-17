import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { categoryOf, stampStyle } from "@/lib/landmarks";
import { celebrate } from "@/lib/badges";

const stampDate = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) : "");

// One passport stamp: name, category icon and check-in date, in a fixed ink and angle per landmark. The name stays
// in the foreground colour so it reads in every theme; the ink colours the frame, icon and date.
export function PassportStamp({ stamp, testid, big = false }) {
  const { ink, angle } = stampStyle(stamp.landmark_id || stamp.id || stamp.name);
  const { Icon, label } = categoryOf(stamp.category);
  return (
    <div data-testid={testid} title={label} data-ink={ink} data-angle={angle}
      className={`flex flex-col items-center justify-center gap-1 rounded-2xl border-[3px] border-double bg-card p-3 text-center ${big ? "w-56" : "w-full"}`}
      style={{ borderColor: ink, transform: `rotate(${angle}deg)` }}>
      <Icon className={big ? "icon-xl" : "icon-lg"} style={{ color: ink }} aria-hidden="true" />
      <span className={`line-clamp-2 font-fredoka font-bold leading-tight text-foreground ${big ? "text-sub" : "text-detail"}`}>{stamp.name}</span>
      <span className="font-data text-fine" style={{ color: ink }}>{stampDate(stamp.checked_in_at)}</span>
      {stamp.removed && <span data-testid={testid ? `${testid}-removed` : undefined} className="font-data text-fine text-muted-foreground">Removed landmark</span>}
    </div>
  );
}

// The check-in moment: the stamp lands over the page for at most 1.5 s with the shared celebrate() burst. It never
// takes pointer events; under reduced motion it's a static stamp (celebrate() shows its static highlight).
export function StampMoment({ stamp, onDone }) {
  const [shown, setShown] = useState(true);
  useEffect(() => {
    celebrate();
    const t = setTimeout(() => { setShown(false); onDone?.(); }, 1500);
    return () => clearTimeout(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- once per check-in
  if (!shown) return null;
  return createPortal(
    <div aria-live="polite" data-testid="passport-stamp-moment" className="pointer-events-none fixed inset-0 z-[9998] flex items-center justify-center">
      <div className="stamp-moment">
        <PassportStamp stamp={stamp} big testid="passport-stamp-moment-stamp" />
      </div>
    </div>,
    document.body,
  );
}
