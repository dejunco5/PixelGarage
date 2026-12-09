import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { MapContainer, TileLayer, Marker, useMap } from "react-leaflet";
import { MapPin, User, Trash2, Loader2, Flag } from "lucide-react";
import api, { API, mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import ReportDialog from "@/components/ReportDialog";
import CardMediaToggle from "@/components/CardMediaToggle";
import SpriteVignette from "@/components/SpriteVignette";
import ReactionBar from "@/components/ReactionBar";
import SpotlightPills from "@/components/SpotlightPills";
import { carIcon, formatColorLivery, formatTrim, placeLabelFromAddress } from "@/lib/mapUtils";
import RelativeDate from "@/components/RelativeDate";
import { traitLabel } from "@/lib/vehicleTraits";
import { useSettings } from "@/context/SettingsContext";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import MediaPopout from "@/components/MediaPopout";
import ScannedTag from "@/components/ScannedTag";
import ArtStyleTag from "@/components/ArtStyleTag";

// Refresh Leaflet's size once the flipped face becomes visible.
function InvalidateSize() {
  const map = useMap();
  useEffect(() => {
    const t = setTimeout(() => map.invalidateSize(), 250);
    return () => clearTimeout(t);
  }, [map]);
  return null;
}

// Trim a description to whole sentences that fit within maxChars (keeps full
// sentences instead of clamping mid-word). Falls back to a word-boundary cut.
function shortenToSentences(text, maxChars = 150) {
  if (!text) return text;
  const t = String(text).trim();
  if (t.length <= maxChars) return t;
  const parts = t.match(/[^.!?]+[.!?]+|\s*[^.!?]+$/g) || [t];
  let out = "";
  for (const p of parts) {
    if ((out + p).trim().length > maxChars) break;
    out += p;
  }
  out = out.trim();
  if (!out) out = t.slice(0, maxChars).replace(/\s+\S*$/, "") + "…";
  return out;
}

// Community grid flip card. Front = photo/sprite + reactions; back = driver,
// notes, and a minimap. Used in the Community feed grid and in the Community
// spotlight preview popup (Most Loved / Rarest Finds).
export default function FeedCard({ item, hint = false, spotlight, onSpotlightNavigate }) {
  const navigate = useNavigate();
  const { settings } = useSettings();
  const { user } = useAuth();
  const confirm = useConfirm();
  const [deleting, setDeleting] = useState(false);
  const [deleted, setDeleted] = useState(false);
  const [showReport, setShowReport] = useState(false);
  const hasSprite = Boolean(item.sprite_image);
  const [mode, setMode] = useState(
    hasSprite && settings.defaultMedia === "sprite" ? "sprite" : "photo"
  );
  const [flipped, setFlipped] = useState(false);
  const [overlayVisible, setOverlayVisible] = useState(true);
  const [place, setPlace] = useState(null);
  const [tilt, setTilt] = useState(hint);
  const descRef = useRef(null);
  const [descTruncated, setDescTruncated] = useState(false);
  const [showFullDesc, setShowFullDesc] = useState(false);
  const [showImage, setShowImage] = useState(false);

  useEffect(() => {
    const el = descRef.current;
    if (el) setDescTruncated(el.scrollHeight - el.clientHeight > 2);
  }, [flipped, item.description]);

  const handleFlip = () => {
    setTilt(false); // stop the hint once the user interacts
    setOverlayVisible(false); // hide front overlays for the whole animation
    setFlipped((f) => !f);
  };
  const img = mediaUrl(mode === "sprite" && hasSprite ? item.sprite_image : item.original_image);

  const hasLoc = item.lat != null && item.lng != null;
  const obscured = item.location_precision === "obscured";
  const colorLivery = formatColorLivery(item);
  const trimText = formatTrim(item);
  const traits = item.traits || [];

  useEffect(() => {
    if (!flipped || !hasLoc || place) return;
    let cancelled = false;
    fetch(`${API}/geo/reverse?lat=${item.lat}&lng=${item.lng}`)
      .then((r) => r.json())
      .then((d) => {
        if (cancelled) return;
        const name = placeLabelFromAddress(d.address);
        if (name) setPlace(name);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [flipped, hasLoc, place, item.lat, item.lng]);

  const placeText = !hasLoc
    ? "No location available"
    : place || `${obscured ? "≈ " : ""}${item.lat.toFixed(3)}, ${item.lng.toFixed(3)}`;

  const canAdminDelete = Boolean(user?.is_admin) && !user?.is_guest;
  const canReport = Boolean(user) && !user?.is_guest && item.user_id && item.user_id !== user?.user_id;

  const adminDelete = async (e) => {
    e.stopPropagation();
    const ok = await confirm({
      title: "Delete this vehicle? (admin)",
      description: `${item.make || "This vehicle"}${item.model ? " " + item.model : ""} will be permanently deleted from ${item.user_name || "this driver"}'s garage. This can't be undone.`,
      confirmText: "Delete",
      destructive: true,
      holdToConfirm: true,
    });
    if (!ok) return;
    setDeleting(true);
    try {
      await api.delete(`/garage/${item.id}`);
      toast.success("Vehicle deleted");
      setDeleted(true);
    } catch {
      toast.error("Couldn't delete this vehicle.");
      setDeleting(false);
    }
  };

  if (deleted) return null;

  return (
    <div
      data-testid={`feed-card-${item.id}`}
      className="[perspective:1400px]"
      role="button"
      tabIndex={0}
      onClick={handleFlip}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          handleFlip();
        }
      }}
    >
      <div
        className={`relative h-80 w-full cursor-pointer transition-transform duration-500 [transform-style:preserve-3d] ${
          tilt && !flipped ? "animate-hint-tilt" : ""
        }`}
        style={{ transform: flipped ? "rotateY(180deg)" : "rotateY(0deg)" }}
        onTransitionEnd={() => {
          if (!flipped) setOverlayVisible(true);
        }}
      >
        {/* FRONT */}
        <div className="card-cozy absolute inset-0 flex flex-col overflow-hidden p-0 [backface-visibility:hidden]">
          <div className="relative aspect-video overflow-hidden bg-muted">
            <button
              type="button"
              data-testid={`feed-image-${item.id}`}
              onClick={(e) => {
                e.stopPropagation();
                setShowImage(true);
              }}
              className="block h-full w-full cursor-zoom-in"
            >
              <img
                key={mode}
                src={img}
                alt={`${item.make} ${item.model}`}
                className="h-full w-full object-cover animate-in fade-in duration-300"
              />
            </button>
            {mode === "sprite" && hasSprite && <SpriteVignette testid={`feed-vignette-${item.id}`} />}
            {hasSprite && overlayVisible && (
              <div className="absolute left-2 top-2">
                <CardMediaToggle mode={mode} setMode={setMode} testid={`feed-toggle-${item.id}`} />
              </div>
            )}
            {hasLoc && overlayVisible && (
              <span className="chip absolute right-2 top-2 !py-0.5 text-xs">
                <MapPin className="h-3 w-3" />
                {obscured ? "approx" : "located"}
              </span>
            )}
            {overlayVisible && <ScannedTag item={item} className="absolute bottom-2 left-2" testid={`feed-scanned-${item.id}`} />}
          </div>
          <div className="flex flex-1 flex-col gap-2 p-3">
            <div className="flex items-stretch justify-between gap-2">
              <div className="flex flex-col gap-1">
                <p className="font-fredoka text-base font-semibold text-foreground">
                  {item.make} <span className="text-primary">{item.model}</span>
                </p>
                <p className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
                  {[item.vehicle_type, item.year].filter(Boolean).join(" · ") || "—"}
                  {colorLivery && (
                    <span data-testid={`feed-color-${item.id}`} className="text-secondary"> · {colorLivery}</span>
                  )}
                  {trimText && (
                    <span data-testid={`feed-trim-${item.id}`} className="text-secondary"> · {trimText}</span>
                  )}
                </p>
                <ArtStyleTag item={item} testid={`feed-style-${item.id}`} />
              </div>
              {traits.length > 0 && (
                <div
                  data-testid={`feed-traits-${item.id}`}
                  className="flex max-w-[45%] flex-wrap content-start justify-end gap-1"
                >
                  {traits.slice(0, 3).map((t) => (
                    <span
                      key={t}
                      className="rounded-full border-2 border-secondary/40 bg-secondary/10 px-2 py-0.5 font-fredoka text-[10px] font-semibold text-secondary"
                    >
                      {traitLabel(t)}
                    </span>
                  ))}
                </div>
              )}
            </div>
            <div
              className="mt-auto flex flex-col items-center gap-1.5 border-t-2 border-dashed border-border pt-2"
            >
              {(spotlight?.rarest || spotlight?.top_liked) && (
                <SpotlightPills
                  rarest={spotlight?.rarest}
                  topLiked={spotlight?.top_liked}
                  rarestRank={spotlight?.rarest_rank}
                  lovedRank={spotlight?.loved_rank}
                  testidPrefix={`feed-${item.id}`}
                  onNavigate={onSpotlightNavigate}
                  className="justify-center"
                />
              )}
              <ReactionBar
                targetType="vehicle"
                targetId={item.id}
                counts={item.reactions}
                myReaction={item.my_reaction}
                testidPrefix={`feed-${item.id}`}
              />
            </div>
          </div>
        </div>

        {/* BACK */}
        <div className="card-cozy absolute inset-0 flex gap-3 p-4 [backface-visibility:hidden] [transform:rotateY(180deg)]">
          <div className="flex w-2/5 min-h-0 flex-col gap-2.5">
            <button
              data-testid={`feed-driver-${item.id}`}
              onClick={(e) => {
                e.stopPropagation();
                if (item.user_id) navigate(`/u/${item.user_id}`);
              }}
              disabled={!item.user_id}
              className="flex items-center gap-2.5 text-left disabled:cursor-default"
              title={item.user_id ? "View driver profile" : undefined}
            >
              {item.user_picture ? (
                <img
                  src={mediaUrl(item.user_picture)}
                  alt="driver"
                  className={`h-11 w-11 shrink-0 rounded-full object-cover ${FRAME_CLASS[item.user_avatar_frame] || ""}`}
                />
              ) : (
                <span className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[item.user_avatar_frame] || ""}`}>
                  <User className="h-6 w-6" />
                </span>
              )}
              <div className="min-w-0">
                <p className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
                  Spotted by
                </p>
                <p
                  className={`truncate font-fredoka text-sm font-semibold text-foreground ${
                    item.user_id ? "hover:text-primary" : ""
                  }`}
                >
                  {item.user_name || "Anon"}
                </p>
              </div>
            </button>
            <RelativeDate
              iso={item.spotted_at || item.created_at}
              testid={`feed-date-rel-${item.id}`}
              className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground hover:text-foreground"
            />
            {item.description && (
              <div className="relative min-h-0 flex-1 overflow-hidden">
                <p
                  ref={descRef}
                  className="font-nunito text-sm leading-relaxed text-muted-foreground [-webkit-box-orient:vertical] [-webkit-line-clamp:6] [display:-webkit-box] overflow-hidden"
                >
                  {shortenToSentences(item.description)}
                </p>
                <div className="pointer-events-none absolute inset-x-0 bottom-0 h-5 bg-gradient-to-t from-card to-transparent" />
                {descTruncated && (
                  <button
                    data-testid={`feed-readmore-${item.id}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      setShowFullDesc(true);
                    }}
                    className="absolute bottom-0 right-0 z-10 rounded-tl-md bg-card pl-2 font-vt323 text-[11px] uppercase tracking-wider text-primary transition-colors hover:text-primary/70"
                  >
                    more
                  </button>
                )}
              </div>
            )}
            {(canReport || canAdminDelete) && (
              <div className="mt-auto flex shrink-0 flex-wrap gap-1.5">
                {canReport && (
                  <button
                    data-testid={`feed-report-${item.id}`}
                    onClick={(e) => { e.stopPropagation(); setShowReport(true); }}
                    className="flex items-center justify-center gap-1.5 rounded-lg border-2 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:border-destructive/50 hover:text-destructive"
                  >
                    <Flag className="h-3.5 w-3.5" /> Report
                  </button>
                )}
                {canAdminDelete && (
                  <button
                    data-testid={`feed-admin-delete-${item.id}`}
                    onClick={adminDelete}
                    disabled={deleting}
                    className="flex items-center justify-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-3 py-1.5 font-fredoka text-xs font-semibold text-destructive transition-colors hover:bg-destructive hover:text-destructive-foreground disabled:opacity-60"
                  >
                    {deleting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                    Delete (admin)
                  </button>
                )}
              </div>
            )}
          </div>
          <div className="flex min-h-0 flex-1 flex-col gap-1.5">
            <div className="relative min-h-0 flex-1 overflow-hidden rounded-lg border-2 border-border bg-muted">
              {flipped && hasLoc ? (
                <>
                  <MapContainer
                    center={[item.lat, item.lng]}
                    zoom={obscured ? 11 : 14}
                    dragging={false}
                    scrollWheelZoom={false}
                    doubleClickZoom={false}
                    zoomControl={false}
                    attributionControl={false}
                    className="h-full w-full"
                  >
                    <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                    <Marker position={[item.lat, item.lng]} icon={carIcon(obscured)} />
                    <InvalidateSize />
                  </MapContainer>
                  <button
                    data-testid={`feed-open-map-${item.id}`}
                    title="Open in map"
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/map?lat=${item.lat}&lng=${item.lng}&id=${item.id}`);
                    }}
                    className="absolute inset-0 z-[1000] cursor-pointer"
                  />
                </>
              ) : (
                <div className="flex h-full flex-col items-center justify-center gap-1.5 text-muted-foreground">
                  <MapPin className="h-6 w-6" />
                  <span className="font-vt323 text-[13px] uppercase tracking-wider">
                    No location available
                  </span>
                </div>
              )}
            </div>
            <span className="flex items-center gap-1 truncate font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
              {hasLoc && <MapPin className="h-3 w-3 shrink-0" />}
              {placeText}
            </span>
          </div>
        </div>
      </div>

      <MediaPopout
        item={item}
        open={showImage}
        onClose={() => setShowImage(false)}
        mode={mode}
        setMode={setMode}
      />

      <Dialog open={showFullDesc} onOpenChange={setShowFullDesc}>
        <DialogContent
          onClick={(e) => e.stopPropagation()}
          data-testid={`feed-desc-dialog-${item.id}`}
          className="max-w-md"
        >
          <DialogHeader>
            <DialogTitle className="font-fredoka">
              {item.make} <span className="text-primary">{item.model}</span>
            </DialogTitle>
          </DialogHeader>
          <p className="max-h-[60vh] overflow-y-auto whitespace-pre-line font-nunito text-sm leading-relaxed text-muted-foreground">
            {item.description}
          </p>
        </DialogContent>
      </Dialog>

      <ReportDialog
        open={showReport}
        onClose={() => setShowReport(false)}
        targetType="vehicle"
        targetId={item.id}
        targetLabel={[item.make, item.model].filter(Boolean).join(" ")}
      />
    </div>
  );
}
