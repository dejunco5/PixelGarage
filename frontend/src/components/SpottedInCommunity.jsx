import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Loader2, Users, CalendarRange, User } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useVehicleDrawer } from "@/context/VehicleDrawerContext";
import { InfoSection, CompactCard, CardDetail, VehicleTitle, COMPACT_GRID_CLASS } from "@/components/InfoBlocks";
import { CompactThumb } from "@/components/SimilarVehicles";

// Encyclopedia entry: newest public community vehicles of this make/model (within the entry's
// year range when it has one). Each opens its info in the shared shell; "See all" opens the feed.
export default function SpottedInCommunity({ make, model, yearRange = "", memberCount = 0, seeAllTestid }) {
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
    <InfoSection icon={Users} testid="encyclopedia-community-section"
      title={memberCount > 0 ? `Spotted in the community · ${memberCount} ${memberCount === 1 ? "member" : "members"}` : "Spotted in the community"}>
      {data === null ? (
        <p className="flex items-center gap-2 font-nunito text-sm text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin" /> Looking for spots…</p>
      ) : data.vehicles.length ? (
        <div className={COMPACT_GRID_CLASS}>
          {data.vehicles.map((v) => (
            <CompactCard
              key={v.id}
              testid={`encyclopedia-community-vehicle-${v.id}`}
              onClick={() => openVehicle(v.id, { own: Boolean(user && v.user_id === user.user_id && !user.is_guest) })}
              title={<VehicleTitle make={v.make} model={v.model} />}
              thumb={<CompactThumb src={v.sprite_image || v.original_image} alt={`${v.make} ${v.model}`} />}
            >
              <CardDetail icon={CalendarRange}>{v.year || "Year unknown"}</CardDetail>
              <CardDetail icon={User}>{v.user_name || "Anon"}</CardDetail>
            </CompactCard>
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
