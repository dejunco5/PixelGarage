import { useEffect, useState } from "react";
import { Car, GitBranch, SquareStack } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { InfoSection, CompactCard, CardDetail, VehicleTitle, COMPACT_GRID_CLASS } from "@/components/InfoBlocks";
import { TYPE_ICONS } from "@/components/EncyclopediaCard";

// Thumbnail for compact vehicle cards: the image, or the type-icon placeholder (also on load failure).
export function CompactThumb({ src, alt = "", Icon = Car, imgTestid, placeholderTestid, contain = false }) {
  const [failed, setFailed] = useState(false);
  return src && !failed ? (
    <img src={mediaUrl(src)} alt={alt} loading="lazy" onError={() => setFailed(true)} data-testid={imgTestid} className={`h-full w-full ${contain ? "object-contain p-1" : "object-cover"}`} />
  ) : (
    <span data-testid={placeholderTestid} className="flex h-full w-full items-center justify-center bg-gradient-to-br from-primary/10 via-muted to-muted text-foreground">
      <Icon className="icon-md" />
    </span>
  );
}

// Encyclopedia entry: up to 6 similar models (server-ranked by body style, type, years, make).
export default function SimilarVehicles({ entryKey }) {
  const [rows, setRows] = useState([]);
  useEffect(() => {
    if (!entryKey) return undefined;
    let alive = true;
    api.get("/encyclopedia/similar", { params: { key: entryKey } })
      .then(({ data }) => alive && setRows(Array.isArray(data?.entries) ? data.entries : []))
      .catch(() => alive && setRows([]));
    return () => { alive = false; };
  }, [entryKey]);
  if (!rows.length) return null;
  return (
    <InfoSection icon={SquareStack} title="Similar vehicles" testid="encyclopedia-similar-section">
      <div className={COMPACT_GRID_CLASS}>
        {rows.map((r) => (
          <CompactCard
            key={r.key}
            to={`/encyclopedia/${encodeURIComponent(r.key)}`}
            testid={`encyclopedia-similar-${r.make_model_key}`}
            title={<VehicleTitle make={r.make} model={r.model} />}
            thumb={<CompactThumb src={r.image} Icon={TYPE_ICONS[r.vehicle_type] || Car}
              imgTestid={`encyclopedia-similar-img-${r.make_model_key}`} placeholderTestid={`encyclopedia-similar-placeholder-${r.make_model_key}`} />}
          >
            {(r.generation || r.year_range) && (
              <CardDetail icon={GitBranch}>{[r.generation, String(r.year_range || "").replace(/\s*[-–]\s*/, "–")].filter(Boolean).join(" · ")}</CardDetail>
            )}
          </CompactCard>
        ))}
      </div>
    </InfoSection>
  );
}
