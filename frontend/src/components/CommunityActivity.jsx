import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MessageCircle, Heart, Camera, CalendarDays } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import RoutePreview from "@/components/RoutePreview";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { DiscoverGroup } from "@/components/DiscoverBlocks";
import { CompactCard, CardTitle, VehicleTitle, COMPACT_ROW_CLASS, COMPACT_ROW_ITEM, InfoPill } from "@/components/InfoBlocks";
import { CompactThumb } from "@/components/SimilarVehicles";

// Community → "This week": most discussed posts + most-loved event photo.
export default function CommunityActivity({ openVehicle }) {
  const navigate = useNavigate();
  const { openRoute } = useRouteDrawer();
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/community/activity").then(({ data: d }) => setData(d)).catch(() => setData(null)); }, []);
  if (!data || (!data.most_discussed?.length && !data.top_photo)) return null;
  const open = (t) => (t.kind === "route" ? openRoute(t.id, { from: "/feed?view=discover" }) : t.kind === "event" ? navigate(`/events/${t.id}`) : openVehicle(t.id));
  const p = data.top_photo;
  return (
    <div data-testid="community-activity" className="flex flex-col gap-5">
      {data.most_discussed?.length > 0 && (
        <DiscoverGroup icon={MessageCircle} title="Most discussed this week" testid="most-discussed">
          <div className={COMPACT_ROW_CLASS}>
            {data.most_discussed.map((t) => (
              <CompactCard key={`${t.kind}-${t.id}`} testid={`discussed-${t.id}`} onClick={() => open(t)} className={COMPACT_ROW_ITEM}
                title={t.kind === "vehicle" && (t.make || t.model) ? <VehicleTitle make={t.make} model={t.model} /> : t.label}
                thumb={t.kind === "route" ? <RoutePreview path={t.path} className="h-full w-full" />
                  : t.image ? <CompactThumb src={t.image} contain={t.kind !== "event"} />
                  : <span className="flex h-full w-full items-center justify-center"><CalendarDays className="icon-lg text-primary/50" /></span>}>
                <span className="block"><InfoPill size="sm" tone="primary" icon={MessageCircle}>{t.comments}</InfoPill></span>
              </CompactCard>
            ))}
          </div>
        </DiscoverGroup>
      )}
      {p && (
        <DiscoverGroup icon={Camera} title="Most loved event photo" testid="photo-of-week-group">
          <button type="button" data-testid="photo-of-week" onClick={() => navigate(`/events/${p.event_id}?photo=${p.id}`)}
            className="card-cozy group block w-full max-w-sm overflow-hidden p-0 text-left transition-transform hover:-translate-y-0.5">
            <img src={mediaUrl(p.image)} alt="" className="aspect-[4/3] w-full object-cover" />
            <div className="flex items-center justify-between gap-2 px-3 py-2">
              <span className="min-w-0">
                <CardTitle small truncate>{p.event_title}</CardTitle>
                <span className="block truncate font-nunito text-detail text-muted-foreground">by {p.user_name}</span>
              </span>
              <InfoPill size="sm" tone="primary" icon={Heart}>{p.heart_count}</InfoPill>
            </div>
          </button>
        </DiscoverGroup>
      )}
    </div>
  );
}
