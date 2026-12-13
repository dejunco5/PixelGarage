import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Loader2, Trash2, Flame,
  Globe, Lock, User, Radio, MousePointerClick, Upload, Navigation, Download, MapPinned, PenLine, Flag, Tag, Ruler, Clock,
} from "lucide-react";
import api, { mediaUrl, moderationReject } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import { SkeletonCard } from "@/components/Skeleton";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import RouteMap from "@/components/RouteMap";
import ReactionBar from "@/components/ReactionBar";
import { RouteTagSelector, RouteTagChips } from "@/components/RouteTags";
import SignUpNudge from "@/components/SignUpNudge";
import ShareMenu from "@/components/ShareMenu";
import ReportDialog from "@/components/ReportDialog";
import RelativeDate from "@/components/RelativeDate";
import { FieldError } from "@/components/FieldError";
import { formatDistance, formatDuration, formatTemp, weatherIcon } from "@/lib/routeUtils";
import VisibilityPicker, { VEHICLE_VISIBILITY_HINTS } from "@/components/VisibilityPicker";
import CommentsSection from "@/components/CommentsSection";

// Owner toggles Private ↔ Public (Private = hidden from feeds, shareable by link).
const VIS_META = {
  private: { label: "Private", Icon: Lock, next: "public" },
  public: { label: "Public", Icon: Globe, next: "private" },
};
const VIS_TOAST = {
  private: "Route is now private — hidden from the feed, shareable by link",
  public: "Route is now public",
};

const SOURCE_META = {
  live: { label: "Recorded", Icon: Radio },
  manual: { label: "Drawn", Icon: MousePointerClick },
  gpx: { label: "Imported", Icon: Upload },
};

// Shared route-detail body used by both the full RouteDetailPage (variant="page")
// and the mobile RouteDrawer (variant="drawer"). Owner edit controls work in both.
export default function RouteDetailContent({ id, variant = "page", onClose, onDeleted }) {
  const navigate = useNavigate();
  const { user, setUser } = useAuth();
  const confirm = useConfirm();
  const [route, setRoute] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [noteText, setNoteText] = useState("");
  const [tagsSel, setTagsSel] = useState([]);
  const [savingNote, setSavingNote] = useState(false);
  const [savingTags, setSavingTags] = useState(false);
  const [loadErr, setLoadErr] = useState(false);
  const [retry, setRetry] = useState(0);
  const [noteErr, setNoteErr] = useState("");
  const [togglingVis, setTogglingVis] = useState(false);
  const [showReport, setShowReport] = useState(false);

  const isDrawer = variant === "drawer";
  const go = (to) => {
    onClose?.();
    navigate(to);
  };

  const toggleVisibility = async (target) => {
    if (togglingVis) return;
    const next = target || (VIS_META[route.visibility] || VIS_META.private).next;
    const prev = route.visibility;
    setTogglingVis(true);
    setRoute((r) => ({ ...r, visibility: next }));
    try {
      await api.put(`/routes/${id}/visibility`, { visibility: next });
      window.dispatchEvent(new CustomEvent("pg:route-updated", { detail: { id, visibility: next } }));
      toast.success(VIS_TOAST[next]);
    } catch {
      setRoute((r) => ({ ...r, visibility: prev }));
      toast.error("Couldn't update visibility. Please try again.");
    } finally {
      setTogglingVis(false);
    }
  };

  useEffect(() => {
    let active = true;
    setRoute(null);
    setNotFound(false);
    setLoadErr(false);
    api
      .get(`/routes/${id}`)
      .then(({ data }) => {
        if (!active) return;
        setRoute(data);
        setNoteText(data.description || "");
        setTagsSel(data.tags || []);
      })
      .catch((e) => {
        if (!active) return;
        const st = e.response?.status;
        if (st === 404 || st === 403) setNotFound(true);
        else setLoadErr(true);
      });
    return () => {
      active = false;
    };
  }, [id, navigate, setUser, retry]);

  const remove = async (admin = false) => {
    const ok = await confirm({
      title: admin ? "Delete this route? (admin)" : "Delete this route?",
      description: admin
        ? `“${route?.name || "This route"}” will be permanently deleted from ${route?.user_name || "this user"}'s account. This can't be undone.`
        : `“${route?.name || "This route"}” will be permanently deleted. This can't be undone.`,
      confirmText: "Delete",
      destructive: admin || undefined,
      holdToConfirm: admin || undefined,
    });
    if (!ok) return;
    setDeleting(true);
    try {
      await api.delete(`/routes/${id}`);
      toast.success("Route deleted");
      window.dispatchEvent(new CustomEvent("pg:route-deleted", { detail: { id } }));
      if (onDeleted) {
        onDeleted(id);
      } else {
        navigate(user?.user_id === route?.user_id ? "/garage?tab=routes" : "/feed?tab=routes");
      }
    } catch {
      toast.error("Couldn't delete this route. Please try again.");
      setDeleting(false);
    }
  };

  // Vibes and notes save separately; the endpoint takes both, so send the saved value of the other.
  const saveRoute = async (patch, okMsg, setBusy) => {
    setBusy(true);
    if (patch.notes != null) setNoteErr("");
    try {
      const { data } = await api.put(`/routes/${id}/notes`, { notes: route.description || "", tags: route.tags || [], ...patch });
      setRoute((r) => ({ ...r, description: data.notes, tags: data.tags || [] }));
      window.dispatchEvent(new CustomEvent("pg:route-updated", { detail: { id, description: data.notes, tags: data.tags || [] } }));
      if (patch.tags) setTagsSel(data.tags || []);
      toast.success(okMsg);
    } catch (e) {
      const m = moderationReject(e);
      if (m && patch.notes != null) setNoteErr(m.message);
      else toast.error("Couldn't save. Please try again.");
    } finally {
      setBusy(false);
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
<gpx version="1.1" creator="Art Garage" xmlns="http://www.topografix.com/GPX/1/1">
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
      <div data-testid="route-detail-notfound" className="card-cozy p-12 text-center">
        <p className="font-fredoka text-xl font-semibold text-foreground">Route not found</p>
      </div>
    );
  }

  if (loadErr) {
    return (
      <div data-testid="route-detail-load-error" className="card-cozy flex flex-col items-center gap-3 p-12 text-center">
        <p className="font-fredoka text-xl font-semibold text-foreground">Couldn't load this route</p>
        <p className="font-nunito text-sm text-muted-foreground">Please check your connection and try again.</p>
        <button type="button" data-testid="route-detail-retry" onClick={() => setRetry((n) => n + 1)} className="btn-ghost-cozy px-5 py-2.5 text-sm">Try again</button>
      </div>
    );
  }

  if (!route) {
    return <div className="p-2"><SkeletonCard className="min-h-96" /></div>;
  }

  const isGuest = user?.is_guest;
  const isOwner = user?.user_id === route.user_id && !isGuest;
  const src = SOURCE_META[route.source] || SOURCE_META.live;

  return (
    <div data-testid={isDrawer ? "route-detail-drawer-body" : "route-detail-page"}>
      <div
        className="card-cozy mb-5 overflow-hidden p-0"
        data-vaul-no-drag
        onPointerDown={isDrawer ? (e) => e.stopPropagation() : undefined}
        onTouchStart={isDrawer ? (e) => e.stopPropagation() : undefined}
      >
        <RouteMap points={route.points || []} height={isDrawer ? "40vh" : "56vh"} />
      </div>

      <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className={`font-fredoka font-bold leading-tight tracking-tight text-foreground ${isDrawer ? "text-2xl" : "text-3xl sm:text-4xl"}`}>
            {route.name}
          </h1>
          <p data-testid="route-detail-driven" className="mt-1 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
            Driven{" "}
            <RelativeDate
              iso={route.driven_at || route.created_at}
              dateOnly
              testid="route-detail-date"
              className="text-secondary hover:text-foreground"
            />
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {route.visibility !== "public" && (
              <span data-testid="route-private-pill" className="flex items-center gap-1 rounded-full border-2 border-border bg-muted px-2 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground">
                <Lock className="h-3 w-3" /> Private
              </span>
            )}
            <span className="flex items-center gap-1 rounded-full border-2 border-border bg-muted px-2 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground">
              <src.Icon className="h-3 w-3" /> {src.label}
            </span>
            {route.distance_km != null && (
              <span data-testid="route-detail-distance" className="flex items-center gap-1 rounded-full border-2 border-border bg-muted px-2 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground">
                <Ruler className="h-3 w-3" /> {formatDistance(route.distance_km)}
              </span>
            )}
            {route.duration_sec != null && (
              <span data-testid="route-detail-duration" className="flex items-center gap-1 rounded-full border-2 border-border bg-muted px-2 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground">
                <Clock className="h-3 w-3" /> {formatDuration(route.duration_sec)}
              </span>
            )}
            {route.weather?.temp_c != null && (() => {
              const W = weatherIcon(route.weather.icon);
              return (
                <span data-testid="route-detail-weather" className="flex items-center gap-1 rounded-full border-2 border-border bg-muted px-2 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground">
                  <W className="h-3 w-3" /> {formatTemp(route.weather.temp_c)}{route.weather.label ? ` · ${route.weather.label}` : ""}
                </span>
              );
            })()}
            {route.trending_rank && (
              <button
                type="button"
                data-testid="route-trending-badge"
                onClick={() => go(`/map?trending=${route.id}`)}
                title={`See it on the community trending routes (currently #${route.trending_rank})`}
                className="flex items-center gap-1 rounded-full border-2 border-[hsl(var(--route-pin))]/50 bg-[hsl(var(--route-pin))]/10 px-2 py-0.5 font-fredoka text-[11px] font-semibold text-[hsl(var(--route-pin))] transition-transform hover:-translate-y-0.5 active:scale-95"
              >
                <Flame className="h-3 w-3" /> #{route.trending_rank} trending
              </button>
            )}
          </div>
        </div>
        <div data-vaul-no-drag onPointerDown={isDrawer ? (e) => e.stopPropagation() : undefined}>
          <ReactionBar
            targetType="route"
            targetId={route.id}
            counts={route.reactions}
            myReaction={route.my_reaction}
            ownerId={route.user_id}
            testidPrefix="route-drawer"
          />
        </div>
      </div>

      <div className="mb-5 flex flex-wrap items-center gap-2">
        {(route.visibility === "public" || isOwner) && route.points?.[0] && (
          <button
            data-testid="route-view-map-btn"
            onClick={() => go(`/map?lat=${route.points[0].lat}&lng=${route.points[0].lng}&rid=${route.id}`)}
            className="btn-ghost-cozy flex items-center gap-2 px-4 py-2.5 text-sm"
          >
            <MapPinned className="h-4 w-4 text-primary" /> Map
          </button>
        )}
        <button
          data-testid="route-navigate-btn"
          onClick={navigateToStart}
          disabled={isGuest}
          title={isGuest ? "Available after signing up" : undefined}
          className="btn-ghost-cozy flex items-center gap-2 px-4 py-2.5 text-sm disabled:pointer-events-none disabled:opacity-50"
        >
          <Navigation className="h-4 w-4 text-primary" /> Navigate
        </button>
        <button
          data-testid="route-gpx-btn"
          onClick={exportGpx}
          disabled={isGuest}
          title={isGuest ? "Available after signing up" : undefined}
          className="btn-ghost-cozy flex items-center gap-2 px-4 py-2.5 text-sm disabled:pointer-events-none disabled:opacity-50"
        >
          <Download className="h-4 w-4 text-primary" /> GPX
        </button>
        <ShareMenu
          testid="route-share-btn"
          menuTestid="route-share-menu"
          label="Share"
          url={`${window.location.origin}/routes/${id}`}
          title={route?.name}
          text={`Check out my "${route?.name}" route on Art Garage`}
          disabled={isGuest}
          tooltip={isGuest ? "Available after signing up" : undefined}
          className="btn-ghost-cozy flex items-center gap-2 px-4 py-2.5 text-sm disabled:pointer-events-none disabled:opacity-50"
        />
        {!isOwner && !isGuest && user && (
          <button
            data-testid="route-report-btn"
            onClick={() => setShowReport(true)}
            className="btn-ghost-cozy flex items-center gap-2 px-4 py-2.5 text-sm text-muted-foreground hover:text-destructive"
          >
            <Flag className="h-4 w-4" /> Report
          </button>
        )}
      </div>

      <SignUpNudge
        testid="route-detail-nudge"
        className="mb-5"
        message="Turn-by-turn navigation, GPX export and sharing are unlocked with a free account — plus you can record your own routes."
      />

      {(isOwner || route.tags?.length > 0) && (
        <div className="mt-8" data-testid="route-vibes-section">
          <div className="mb-3 flex items-center gap-2">
            <Tag className="h-4 w-4 text-secondary" />
            <span className="font-vt323 text-[14px] uppercase tracking-widest text-secondary">Vibes</span>
          </div>
          {isOwner ? (
            <>
              <RouteTagSelector value={tagsSel} onChange={setTagsSel} />
              {JSON.stringify(tagsSel) !== JSON.stringify(route.tags || []) && (
                <button
                  data-testid="route-vibes-save"
                  onClick={() => saveRoute({ tags: tagsSel }, "Vibes saved", setSavingTags)}
                  disabled={savingTags || savingNote}
                  className="btn-primary-cozy mt-3 inline-flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-50"
                >
                  {savingTags && <Loader2 className="h-4 w-4 animate-spin" />} Save vibes
                </button>
              )}
            </>
          ) : (
            <RouteTagChips tags={route.tags} />
          )}
        </div>
      )}

      {(isOwner || route.description) && (
        <div className="mt-10" data-testid="route-notes-section">
          <div className="mb-4 flex items-center gap-2">
            <PenLine className="h-5 w-5 text-primary" />
            <h2 className="font-fredoka text-2xl font-bold text-foreground">Notes</h2>
          </div>
          {isOwner ? (
            <>
              <div
                data-testid="route-notes-privacy"
                className="mb-3 inline-flex items-center gap-1.5 rounded-full border-2 border-border bg-muted px-2.5 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground"
              >
                <Globe className="h-3 w-3" /> Public unless this route is set to Private
              </div>
              <textarea
                data-testid="route-notes-input"
                value={noteText}
                onChange={(e) => { setNoteText(e.target.value); setNoteErr(""); }}
                maxLength={500}
                rows={4}
                placeholder="What made this drive special? Add notes about the scenery, the stops, the company…"
                className="w-full resize-y rounded-xl border-2 border-border bg-card p-4 font-nunito text-sm leading-relaxed text-foreground outline-none transition-colors focus:border-primary"
              />
              <FieldError testid="route-notes-error" message={noteErr} appeal={{ field: "description", text: noteText, context: "Route notes" }} />
              <div className="mt-3 flex items-center justify-between gap-3">
                <span className="font-nunito text-xs text-muted-foreground">{noteText.length}/500</span>
                <button
                  data-testid="route-notes-save"
                  onClick={() => saveRoute({ notes: noteText }, "Notes saved", setSavingNote)}
                  disabled={noteText.trim() === (route.description || "").trim() || savingNote || savingTags}
                  className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5 disabled:opacity-50"
                >
                  {savingNote && <Loader2 className="h-4 w-4 animate-spin" />} Save notes
                </button>
              </div>
            </>
          ) : (
            <p data-testid="route-notes-readonly" className="whitespace-pre-line rounded-xl border-2 border-border bg-card p-4 font-nunito text-sm leading-relaxed text-foreground">
              {route.description}
            </p>
          )}
        </div>
      )}

      <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
        {route.vehicle && (
          <button
            data-testid="route-vehicle"
            onClick={() =>
              route.vehicle.id ? go(`/garage?focus=${route.vehicle.id}`) : go("/garage")
            }
            title={route.vehicle.id ? "View this vehicle in your garage" : undefined}
            className="flex items-center gap-3 rounded-xl border-2 border-border bg-card px-4 py-2.5 text-left transition-transform hover:-translate-y-0.5"
          >
            {route.vehicle.sprite_image && (
              <img
                src={mediaUrl(route.vehicle.sprite_image)}
                alt=""
                className="h-12 w-12 rounded-lg border-2 border-border object-cover"
              />
            )}
            <div>
              <p className="font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
                Driven in
              </p>
              <p className="font-fredoka text-base font-bold text-foreground hover:text-primary">
                {route.vehicle.make} {route.vehicle.model}
              </p>
            </div>
          </button>
        )}

        <button
          data-testid="route-driver"
          onClick={() => route.user_id && go(`/u/${route.user_id}`)}
          className="flex items-center gap-2.5"
        >
          {route.user_picture ? (
            <img src={mediaUrl(route.user_picture)} alt="" className={`h-9 w-9 rounded-full object-cover ${FRAME_CLASS[route.user_avatar_frame] || ""}`} />
          ) : (
            <span className={`flex h-9 w-9 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[route.user_avatar_frame] || ""}`}>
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

      <CommentsSection targetType="route" targetId={route.id} className="mt-10" />

      {isOwner && (
        <section data-testid="route-controls" className="mt-8 border-t-2 border-dashed border-border pt-6">
          <p className="mb-2 font-fredoka text-sm font-semibold text-foreground">Who can see this route</p>
          <VisibilityPicker
            value={route.visibility === "public" ? "public" : "private"}
            onChange={(v) => v !== route.visibility && toggleVisibility(v)}
            hints={VEHICLE_VISIBILITY_HINTS}
            disabled={togglingVis}
            testid="route-visibility"
          />
          <div className="mt-4">
            <button data-testid="route-delete-btn" onClick={() => remove()} disabled={deleting} className="btn-danger-cozy flex items-center gap-1.5 px-4 py-2 text-sm disabled:opacity-60">
              {deleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />} Delete
            </button>
          </div>
        </section>
      )}
      {!isOwner && user?.is_admin && !isGuest && (
        <section className="mt-8 border-t-2 border-dashed border-border pt-6">
          <button data-testid="route-admin-delete-btn" onClick={() => remove(true)} disabled={deleting} className="btn-danger-cozy flex items-center gap-1.5 px-4 py-2 text-sm disabled:opacity-60">
            {deleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />} Delete (admin)
          </button>
        </section>
      )}
      <ReportDialog
        open={showReport}
        onClose={() => setShowReport(false)}
        targetType="route"
        targetId={route.id}
        targetLabel={route.name}
      />
    </div>
  );
}
