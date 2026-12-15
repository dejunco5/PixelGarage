import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Shapes, Car } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { InfoSection } from "@/components/InfoBlocks";
import { TYPE_ICONS } from "@/components/EncyclopediaCard";

function Thumb({ row }) {
  const [failed, setFailed] = useState(false);
  const Icon = TYPE_ICONS[row.vehicle_type] || Car;
  return (
    <span className="relative h-14 w-20 shrink-0 overflow-hidden rounded-lg border-2 border-border bg-muted">
      {row.image && !failed ? (
        <img src={mediaUrl(row.image)} alt="" loading="lazy" onError={() => setFailed(true)}
          data-testid={`encyclopedia-similar-img-${row.make_model_key}`} className="h-full w-full object-cover" />
      ) : (
        <span data-testid={`encyclopedia-similar-placeholder-${row.make_model_key}`}
          className="flex h-full w-full items-center justify-center bg-gradient-to-br from-primary/10 via-muted to-muted text-primary">
          <Icon className="h-6 w-6" />
        </span>
      )}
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
    <InfoSection icon={Shapes} title="Similar vehicles" testid="encyclopedia-similar-section">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {rows.map((r) => (
          <Link
            key={r.key}
            to={`/encyclopedia/${encodeURIComponent(r.key)}`}
            data-testid={`encyclopedia-similar-${r.make_model_key}`}
            className="flex items-center gap-3 rounded-xl border-2 border-border bg-card p-2 pr-4 transition-transform hover:-translate-y-0.5"
          >
            <Thumb row={r} />
            <span className="min-w-0">
              <span className="block truncate font-fredoka text-sm font-semibold text-foreground">{r.make} {r.model}</span>
              {r.year_range && <span className="block font-nunito text-xs text-muted-foreground">{r.year_range}</span>}
            </span>
          </Link>
        ))}
      </div>
    </InfoSection>
  );
}
