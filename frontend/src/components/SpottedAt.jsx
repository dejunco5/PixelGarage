import { useEffect, useState } from "react";
import { Landmark } from "lucide-react";
import api from "@/lib/api";
import { InfoDetail } from "@/components/InfoBlocks";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";

// "Spotted at <landmark>" (Phase 27, REQ-342–344): only for exact locations inside a landmark's check-in range;
// routes list up to 3 in the order passed. Loads after the info page, so it never slows it.
export default function SpottedAt({ kind, id }) {
  const { openLandmark } = useLandmarkDrawer();
  const [items, setItems] = useState([]);
  useEffect(() => {
    if (!id) return;
    let live = true;
    api.get(`/spotted/${kind}/${id}`).then(({ data }) => { if (live) setItems(data.items || []); }).catch(() => {});
    return () => { live = false; };
  }, [kind, id]);
  if (!items.length) return null;
  return (
    <InfoDetail icon={Landmark} testid={`${kind}-spotted-at`}>
      {kind === "route" ? "Passes " : "Spotted at "}
      {items.map((lm, i) => (
        <span key={lm.id}>
          {i > 0 && (i === items.length - 1 ? " and " : ", ")}
          <span role="button" tabIndex={0} data-testid={`${kind}-spotted-${lm.id}`} onClick={() => openLandmark(lm.id)}
            onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openLandmark(lm.id); } }}
            className="cursor-pointer font-semibold text-secondary underline-offset-2 hover:underline">{lm.name}</span>
        </span>
      ))}
    </InfoDetail>
  );
}
