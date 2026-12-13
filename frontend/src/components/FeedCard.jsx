import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { MapPin, Trash2, Loader2, Flag, BookOpen } from "lucide-react";
import api, { API, mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import ReportDialog from "@/components/ReportDialog";
import CardMediaToggle from "@/components/CardMediaToggle";
import useFlipClass from "@/lib/useFlipClass";
import SpriteVignette from "@/components/SpriteVignette";
import ReactionBar from "@/components/ReactionBar";
import SpotlightPills from "@/components/SpotlightPills";
import { formatColorLivery, formatTrim, placeLabelFromAddress } from "@/lib/mapUtils";
import RelativeDate from "@/components/RelativeDate";
import { traitLabel } from "@/lib/vehicleTraits";
import { useSettings } from "@/context/SettingsContext";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import MediaPopout from "@/components/MediaPopout";
import ScannedTag from "@/components/ScannedTag";
import CardCredit from "@/components/CardCredit";
import RarityBadge from "@/components/RarityBadge";
import KindPills from "@/components/KindPills";
import { tierFromScore } from "@/lib/rarity";
import { TypeLine } from "@/lib/kind";
import CommentCount from "@/components/CommentCount";

// Refresh Leaflet's size once the flipped face becomes visible.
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
  // Comment/mention notifications deep-link with ?focus=<id>&comments=1 to open the full view.
  const [showImage, setShowImage] = useState(() => {
    const q = new URLSearchParams(window.location.search);
    return q.get("comments") === "1" && q.get("focus") === item.id;
  });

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
  const flipCls = useFlipClass(mode);

  const hasLoc = item.lat != null && item.lng != null;
  const obscured = item.location_precision === "obscured";
  const colorLivery = formatColorLivery(item);
  const trimText = formatTrim(item);
  const traits = item.traits || [];
  const rarity = item.rarity_score != null ? {
    tier: tierFromScore(item.rarity_score), score: item.rarity_score, reason: item.rarity_reason || null,
    kind: item.is_toy ? "toy" : item.is_fictional ? "fictional" : "",
  } : null;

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
        // Only the card itself flips; Enter/Space on its buttons (image, reactions, links) work normally.
        if (e.target !== e.currentTarget) return;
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
                className={`h-full w-full object-cover ${flipCls}`}
              />
            </button>
            {mode === "sprite" && hasSprite && <SpriteVignette testid={`feed-vignette-${item.id}`} />}
            {hasSprite && overlayVisible && (
              <div className="absolute left-2 top-2">
                <CardMediaToggle mode={mode} setMode={setMode} testid={`feed-toggle-${item.id}`} />
              </div>
            )}
          </div>
          <div className="flex flex-1 flex-col gap-2 p-3">
            <div className="flex flex-col gap-1">
              <p className="font-fredoka text-base font-semibold text-foreground">
                {item.make} <span className="text-primary">{item.model}</span>
              </p>
              <p className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground"><TypeLine item={item} /></p>
            </div>
            {(rarity || item.is_toy || item.is_fictional || spotlight?.rarest || spotlight?.top_liked) && (
              <div className="flex flex-wrap items-center gap-1.5" data-testid={`feed-pills-${item.id}`}>
                {rarity && <RarityBadge rarity={rarity} size="sm" testid={`feed-rarity-${item.id}`} />}
                <KindPills item={item} testid={`feed-kind-${item.id}`} />
                {(spotlight?.rarest || spotlight?.top_liked) && (
                  <SpotlightPills
                    rarest={spotlight?.rarest}
                    topLiked={spotlight?.rarest ? false : spotlight?.top_liked}
                    rarestRank={spotlight?.rarest_rank}
                    lovedRank={spotlight?.loved_rank}
                    testidPrefix={`feed-${item.id}`}
                    onNavigate={onSpotlightNavigate}
                  />
                )}
              </div>
            )}
            <div className="mt-auto flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2">
              <CardCredit userId={item.user_id} name={item.user_name} picture={item.user_picture}
                frame={item.user_avatar_frame} testid={`feed-credit-${item.id}`} />
              <div className="flex items-center gap-2">
                <CommentCount count={item.comment_count} targetType="vehicle" targetId={item.id} testid={`feed-comments-${item.id}`} />
                <ReactionBar
                  targetType="vehicle"
                  targetId={item.id}
                  counts={item.reactions}
                  myReaction={item.my_reaction}
                  ownerId={item.user_id}
                  testidPrefix={`feed-${item.id}`}
                />
              </div>
            </div>
          </div>
        </div>

        {/* BACK */}
        <div className="card-cozy absolute inset-0 flex flex-col gap-3 overflow-y-auto p-4 [backface-visibility:hidden] [transform:rotateY(180deg)]">
          <p className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground" data-testid={`feed-spotted-${item.id}`}>
            Spotted{" "}
            <RelativeDate
              iso={item.spotted_at || item.created_at}
              testid={`feed-date-rel-${item.id}`}
              className="text-secondary hover:text-foreground"
            />
          </p>
          <dl className="grid grid-cols-[auto_1fr] items-baseline gap-x-3 gap-y-1 font-nunito text-sm" data-testid={`feed-details-${item.id}`}>
            {[["Colour", colorLivery], ["Trim", trimText], ["Generation", item.generation], ["Year", item.year], ["Place", hasLoc ? placeText : null]]
              .filter(([, v]) => v)
              .map(([k, v]) => (
                <div key={k} className="contents">
                  <dt className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">{k}</dt>
                  <dd className="truncate text-foreground">{v}</dd>
                </div>
              ))}
          </dl>
          {traits.length > 0 && (
            <div data-testid={`feed-traits-${item.id}`} className="flex flex-wrap gap-1">
              {traits.map((t) => (
                <span key={t} className="rounded-full border-2 border-secondary/40 bg-secondary/10 px-2 py-0.5 font-fredoka text-[10px] font-semibold text-secondary">
                  {traitLabel(t)}
                </span>
              ))}
            </div>
          )}
          <div className="flex flex-wrap items-center gap-1.5">
            <ScannedTag item={item} testid={`feed-scanned-${item.id}`} />
            {hasLoc && (
              <span className="chip !py-0.5 text-xs" data-testid={`feed-located-${item.id}`}>
                <MapPin className="h-3 w-3" /> {obscured ? "Approx" : "Located"}
              </span>
            )}
          </div>
          <div className="mt-auto flex flex-wrap gap-1.5">
            {hasLoc && (
              <button data-testid={`feed-open-map-${item.id}`} className="btn-pill-cozy gap-1.5 px-3 py-1.5 text-xs"
                onClick={(e) => { e.stopPropagation(); navigate(`/map?lat=${item.lat}&lng=${item.lng}&id=${item.id}`); }}>
                <MapPin className="h-3.5 w-3.5" /> View on map
              </button>
            )}
            {item.has_encyclopedia && <button data-testid={`feed-encyclopedia-${item.id}`} className="btn-pill-cozy gap-1.5 px-3 py-1.5 text-xs"
              onClick={(e) => { e.stopPropagation(); navigate(`/encyclopedia/model/${encodeURIComponent(`${item.make}|${item.model}`.toLowerCase())}`); }}>
              <BookOpen className="h-3.5 w-3.5" /> Encyclopedia entry
            </button>}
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
                className="btn-danger-cozy flex items-center justify-center gap-1.5 px-3 py-1.5 text-xs disabled:opacity-60"
              >
                {deleting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                Delete (admin)
              </button>
            )}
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
