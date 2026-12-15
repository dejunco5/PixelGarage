import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Loader2, Users } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useVehicleDrawer } from "@/context/VehicleDrawerContext";
import { InfoSection } from "@/components/InfoBlocks";

// Encyclopedia entry: newest public community vehicles of this make/model (within the entry's
// year range when it has one). Each opens its info in the shared shell; "See all" opens the feed.
export default function SpottedInCommunity({ make, model, yearRange = "", seeAllTestid }) {
  const { user } = useAuth();
  const { openVehicle } = useVehicleDrawer();
  const [data, setData] = useState(null);
  useEffect(() => {
    let alive = true;
    api.get("/encyclopedia/community", { params: { make, model, year_range: yearRange, limit: 12 } })
      .then(({ data: d }) => alive && setData({ vehicles: Array.isArray(d?.vehicles) ? d.vehicles : [], total: d?.total || 0 }))
      .catch(() => alive && setData({ vehicles: [], total: 0 }));
    return () => { alive = false; };
  }, [make, model, yearRange]);

  return (
    <InfoSection icon={Users} title="Spotted in the community" testid="encyclopedia-community-section">
      {data === null ? (
        <p className="flex items-center gap-2 font-nunito text-sm text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin" /> Looking for spots…</p>
      ) : data.vehicles.length ? (
        <div className="grid grid-cols-3 gap-3 sm:grid-cols-5 lg:grid-cols-6">
          {data.vehicles.map((v) => (
            <button
              key={v.id}
              type="button"
              data-testid={`encyclopedia-community-vehicle-${v.id}`}
              onClick={() => openVehicle(v.id, { own: Boolean(user && v.user_id === user.user_id && !user.is_guest) })}
              className="overflow-hidden rounded-xl border-2 border-border bg-card text-left transition-transform hover:-translate-y-0.5"
            >
              <img src={mediaUrl(v.sprite_image || v.original_image)} alt={`${v.make} ${v.model}`} className="aspect-square w-full bg-muted object-cover" />
              <span className="block truncate px-2 pt-1.5 font-fredoka text-xs font-semibold text-foreground">{v.year || "Year unknown"}</span>
              <span className="block truncate px-2 pb-1.5 font-nunito text-[11px] text-muted-foreground">{v.user_name || "Anon"}</span>
            </button>
          ))}
        </div>
      ) : (
        <p data-testid="encyclopedia-community-empty" className="font-nunito text-sm text-muted-foreground">
          No one has spotted one in the community yet.
        </p>
      )}
      <Link
        to={`/feed?q=${encodeURIComponent(`${make} ${model}`)}`}
        data-testid={seeAllTestid}
        className="btn-ghost-cozy mt-4 inline-flex items-center gap-2 px-4 py-2 text-sm"
      >
        <Users className="h-4 w-4 text-primary" /> See all in Community
        {data?.total > data?.vehicles.length && <span className="text-muted-foreground">({data.total})</span>}
      </Link>
    </InfoSection>
  );
}
