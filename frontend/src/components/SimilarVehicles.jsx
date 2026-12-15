import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Shapes } from "lucide-react";
import api from "@/lib/api";
import { InfoSection, InfoPill } from "@/components/InfoBlocks";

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
            className="flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-card px-4 py-3 transition-transform hover:-translate-y-0.5"
          >
            <span className="min-w-0">
              <span className="block truncate font-fredoka text-sm font-semibold text-foreground">{r.make} {r.model}</span>
              {r.year_range && <span className="block font-nunito text-xs text-muted-foreground">{r.year_range}</span>}
            </span>
            {r.body_style && <InfoPill>{r.body_style}</InfoPill>}
          </Link>
        ))}
      </div>
    </InfoSection>
  );
}
