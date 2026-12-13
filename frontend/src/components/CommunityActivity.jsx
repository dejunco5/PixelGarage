import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MessageCircle, Heart, Camera, CalendarDays } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import RoutePreview from "@/components/RoutePreview";
import { useRouteDrawer } from "@/context/RouteDrawerContext";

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
    <div data-testid="community-activity" className="mt-6 grid gap-4 lg:grid-cols-[1fr_minmax(0,18rem)]">
      {data.most_discussed?.length > 0 && (
        <div data-testid="most-discussed">
          <div className="mb-2 flex items-center gap-1.5">
            <MessageCircle className="h-4 w-4 text-primary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Most discussed this week</span>
          </div>
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
            {data.most_discussed.map((t) => (
              <button key={`${t.kind}-${t.id}`} type="button" data-testid={`discussed-${t.id}`} onClick={() => open(t)} title={t.label}
                className="flex flex-col items-center gap-1 rounded-xl border-2 border-border bg-card p-2 transition-transform hover:-translate-y-0.5">
                <div className="flex h-12 w-full items-center justify-center overflow-hidden rounded-md bg-muted">
                  {t.kind === "route" ? <RoutePreview path={t.path} className="h-full w-full" />
                    : t.image ? <img src={mediaUrl(t.image)} alt="" className={`h-full w-full ${t.kind === "event" ? "object-cover" : "object-contain"}`} />
                    : <CalendarDays className="h-5 w-5 text-primary/50" />}
                </div>
                <span className="line-clamp-1 w-full text-center font-fredoka text-[10px] font-semibold text-foreground">{t.label}</span>
                <span className="flex items-center gap-1 rounded-full bg-primary/15 px-1.5 font-vt323 text-[10px] text-primary">
                  <MessageCircle className="h-2.5 w-2.5" /> {t.comments}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
      {p && (
        <button type="button" data-testid="photo-of-week" onClick={() => navigate(`/events/${p.event_id}?photo=${p.id}`)}
          className="group overflow-hidden rounded-xl border-2 border-border bg-card text-left transition-transform hover:-translate-y-0.5">
          <div className="flex items-center gap-1.5 px-3 pt-2">
            <Camera className="h-4 w-4 text-primary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Most loved event photo</span>
          </div>
          <img src={mediaUrl(p.image)} alt="" className="mt-2 aspect-[4/3] w-full object-cover" />
          <div className="flex items-center justify-between gap-2 px-3 py-2">
            <span className="min-w-0">
              <span className="block truncate font-fredoka text-sm font-semibold text-foreground">{p.event_title}</span>
              <span className="block truncate font-nunito text-xs text-muted-foreground">by {p.user_name}</span>
            </span>
            <span className="flex shrink-0 items-center gap-1 rounded-full bg-primary/15 px-2 font-vt323 text-[12px] text-primary">
              <Heart className="h-3 w-3 fill-primary" /> {p.heart_count}
            </span>
          </div>
        </button>
      )}
    </div>
  );
}
