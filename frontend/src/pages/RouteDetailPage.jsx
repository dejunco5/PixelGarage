import { useState, useEffect } from "react";
import { useParams, useNavigate, useLocation, Link } from "react-router-dom";
import { toast } from "sonner";
import {
  Route as RouteIcon, Loader2, Clock, MapPin, Share2, Trash2, ArrowLeft,
  Globe, Lock, User, Radio, MousePointerClick, Upload, Navigation, Download,
} from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import RouteMap from "@/components/RouteMap";
import { formatDistance, formatDuration, formatDrivenDate, formatTemp, weatherIcon } from "@/lib/routeUtils";

const SOURCE_META = {
  live: { label: "Recorded", Icon: Radio },
  manual: { label: "Drawn", Icon: MousePointerClick },
  gpx: { label: "Imported", Icon: Upload },
};

function Stat({ Icon, label, value }) {
  return (
    <div className="flex items-center gap-2.5 rounded-xl border-2 border-border bg-card px-4 py-3">
      <Icon className="h-5 w-5 shrink-0 text-primary" />
      <div className="min-w-0">
        <p className="font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">{label}</p>
        <p className="truncate font-fredoka text-base font-bold text-foreground">{value}</p>
      </div>
    </div>
  );
}

export default function RouteDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { user, setUser } = useAuth();
  const [route, setRoute] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    api
      .get(`/routes/${id}`)
      .then(({ data }) => setRoute(data))
      .catch((err) => {
        if (err.response?.status === 401) {
          setUser(false);
          navigate("/login", { replace: true });
          return;
        }
        setNotFound(true);
      });
  }, [id, navigate, setUser]);

  const share = async () => {
    const url = `${window.location.origin}/routes/${id}`;
    try {
      if (navigator.share) {
        await navigator.share({ title: route?.name, url });
      } else {
        await navigator.clipboard.writeText(url);
        toast.success("Route link copied to clipboard");
      }
    } catch {
      /* user cancelled share */
    }
  };

  const remove = async () => {
    setDeleting(true);
    try {
      await api.delete(`/routes/${id}`);
      toast.success("Route deleted");
      navigate(
        location.state?.from ||
          (user?.user_id === route?.user_id ? "/garage?tab=routes" : "/feed?tab=routes")
      );
    } catch {
      toast.error("Could not delete this route");
      setDeleting(false);
    }
  };

  const navigateToStart = () => {
    const p = (route?.points || [])[0];
    if (!p) {
      toast.error("No starting point available for this route");
      return;
    }
    if (!window.confirm("Open your maps app and navigate to this route's starting point?")) return;
    const url = `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lng}`;
    window.open(url, "_blank", "noopener,noreferrer");
  };

  const exportGpx = () => {
    const pts = route?.points || [];
    if (pts.length < 2) {
      toast.error("Not enough points to export a GPX file");
      return;
    }
    if (!window.confirm("Export this route as a GPX file?")) return;
    const esc = (s) =>
      String(s || "").replace(/[<>&'"]/g, (c) =>
        ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", "'": "&apos;", '"': "&quot;" }[c])
      );
    const when = route.driven_at || route.created_at || "";
    const trkpts = pts
      .map((p) => `      <trkpt lat="${p.lat}" lon="${p.lng}"></trkpt>`)
      .join("\n");
    const gpx = `<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="PixelGarage" xmlns="http://www.topografix.com/GPX/1/1">
  <metadata>
    <name>${esc(route.name)}</name>
    <time>${esc(when)}</time>
  </metadata>
  <trk>
    <name>${esc(route.name)}</name>
    <trkseg>
${trkpts}
    </trkseg>
  </trk>
</gpx>`;
    const blob = new Blob([gpx], { type: "application/gpx+xml" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${(route.name || "route").replace(/[^a-z0-9]+/gi, "_").toLowerCase()}.gpx`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    toast.success("GPX file downloaded");
  };

  if (notFound) {
    return (
      <div data-testid="route-detail-page" className="card-cozy p-12 text-center">
        <p className="font-fredoka text-xl font-semibold text-foreground">Route not found</p>
        <Link to="/routes" className="btn-primary-cozy mt-4 inline-flex px-5 py-2.5">
          Back to Routes
        </Link>
      </div>
    );
  }

  if (!route) {
    return (
      <div className="flex justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  const isOwner = user?.user_id === route.user_id;
  const src = SOURCE_META[route.source] || SOURCE_META.live;
  const WIcon = route.weather ? weatherIcon(route.weather.icon) : null;
  const backTo =
    location.state?.from || (isOwner ? "/garage?tab=routes" : "/feed?tab=routes");

  return (
    <div data-testid="route-detail-page">
      <Link
        to={backTo}
        className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-sm font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Back to Routes
      </Link>

      <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <RouteIcon className="h-5 w-5" />
          </span>
          <div>
            <h1 className="font-fredoka text-3xl font-bold leading-tight tracking-tight text-foreground sm:text-4xl">
              {route.name}
            </h1>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <span
                className={`flex items-center gap-1 rounded-full border-2 px-2 py-0.5 font-fredoka text-[11px] font-semibold ${
                  route.visibility === "public"
                    ? "border-primary/40 bg-primary/10 text-primary"
                    : "border-border bg-muted text-muted-foreground"
                }`}
              >
                {route.visibility === "public" ? <Globe className="h-3 w-3" /> : <Lock className="h-3 w-3" />}
                {route.visibility === "public" ? "Public" : "Unlisted"}
              </span>
              <span className="flex items-center gap-1 rounded-full border-2 border-border bg-muted px-2 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground">
                <src.Icon className="h-3 w-3" /> {src.label}
              </span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            data-testid="route-navigate-btn"
            onClick={navigateToStart}
            className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2.5 font-fredoka text-sm font-semibold text-foreground transition-transform hover:bg-muted active:translate-y-1 active:border-b-2"
          >
            <Navigation className="h-4 w-4" /> Navigate
          </button>
          <button
            data-testid="route-gpx-btn"
            onClick={exportGpx}
            className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2.5 font-fredoka text-sm font-semibold text-foreground transition-transform hover:bg-muted active:translate-y-1 active:border-b-2"
          >
            <Download className="h-4 w-4" /> GPX
          </button>
          <button
            data-testid="route-share-btn"
            onClick={share}
            className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2.5 font-fredoka text-sm font-semibold text-foreground transition-transform hover:bg-muted active:translate-y-1 active:border-b-2"
          >
            <Share2 className="h-4 w-4" /> Share
          </button>
          {isOwner && (
            <button
              data-testid="route-delete-btn"
              onClick={remove}
              disabled={deleting}
              className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2.5 font-fredoka text-sm font-semibold text-foreground transition-transform hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2 disabled:opacity-60"
            >
              {deleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
            </button>
          )}
        </div>
      </div>

      {route.description && (
        <p className="mb-5 max-w-2xl font-nunito text-base leading-relaxed text-muted-foreground">
          {route.description}
        </p>
      )}

      <div className="card-cozy mb-5 overflow-hidden p-0">
        <RouteMap points={route.points || []} height="56vh" />
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat Icon={RouteIcon} label="Distance" value={formatDistance(route.distance_km)} />
        <Stat Icon={Clock} label="Duration" value={formatDuration(route.duration_sec) || "—"} />
        <Stat Icon={MapPin} label="Driven" value={formatDrivenDate(route.driven_at)} />
        {route.weather ? (
          <Stat
            Icon={WIcon}
            label={route.weather.label}
            value={route.weather.temp_c != null ? formatTemp(route.weather.temp_c) : "—"}
          />
        ) : (
          <Stat Icon={MapPin} label="Points" value={(route.points || []).length} />
        )}
      </div>

      {/* Vehicle + driver */}
      <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
        {route.vehicle && (
          <div
            data-testid="route-vehicle"
            className="flex items-center gap-3 rounded-xl border-2 border-border bg-card px-4 py-2.5"
          >
            {route.vehicle.sprite_image && (
              <img
                src={route.vehicle.sprite_image}
                alt=""
                className="h-12 w-12 rounded-lg border-2 border-border object-cover"
              />
            )}
            <div>
              <p className="font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
                Driven in
              </p>
              <p className="font-fredoka text-base font-bold text-foreground">
                {route.vehicle.make} {route.vehicle.model}
              </p>
            </div>
          </div>
        )}

        <button
          data-testid="route-driver"
          onClick={() => route.user_id && navigate(`/u/${route.user_id}`)}
          className="flex items-center gap-2.5"
        >
          {route.user_picture ? (
            <img src={route.user_picture} alt="" className="h-9 w-9 rounded-full object-cover" />
          ) : (
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/15 text-primary">
              <User className="h-4 w-4" />
            </span>
          )}
          <span className="text-left">
            <span className="block font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
              Driver
            </span>
            <span className="block font-fredoka text-sm font-semibold text-foreground hover:text-primary">
              {route.user_name || "Anon"}
            </span>
          </span>
        </button>
      </div>
    </div>
  );
}
