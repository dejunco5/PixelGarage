import { useEffect, useState } from "react";
import { Heart, Ruler } from "lucide-react";
import api from "@/lib/api";
import { DiscoverSection } from "@/components/DiscoverBlocks";
import { CompactCard, CardDetail, COMPACT_ROW_CLASS, COMPACT_ROW_ITEM } from "@/components/InfoBlocks";
import RoutePreview from "@/components/RoutePreview";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { formatDistance } from "@/lib/routeUtils";

// Map page: "Most loved routes" row (public routes by hearts, via the feed's Most loved sort). Hidden when none are hearted.
export default function MostLovedRoutes() {
  const [routes, setRoutes] = useState([]);
  const { openRoute } = useRouteDrawer();
  useEffect(() => {
    api.get("/routes/feed", { params: { sort: "hearted", limit: 12 } })
      .then(({ data }) => setRoutes((data || []).filter((r) => (r.reactions?.heart || 0) > 0)))
      .catch(() => setRoutes([]));
  }, []);
  if (!routes.length) return null;
  return (
    <div className="mt-8">
      <DiscoverSection icon={Heart} title="Most loved routes" testid="map-most-loved-routes">
        <div className={COMPACT_ROW_CLASS}>
          {routes.map((r) => (
            <CompactCard key={r.id} testid={`map-loved-route-${r.id}`} title={r.name || "Route"} className={COMPACT_ROW_ITEM}
              onClick={() => openRoute(r.id, { from: "/map" })}
              thumb={<RoutePreview path={r.path} className="h-full w-full" />}>
              {r.distance_km != null && <CardDetail icon={Ruler}>{formatDistance(r.distance_km)}</CardDetail>}
              <CardDetail icon={Heart}>{r.reactions.heart} {r.reactions.heart === 1 ? "heart" : "hearts"}</CardDetail>
            </CompactCard>
          ))}
        </div>
      </DiscoverSection>
    </div>
  );
}
