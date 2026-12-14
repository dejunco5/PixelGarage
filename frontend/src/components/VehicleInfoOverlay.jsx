import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { createPortal } from "react-dom";
import { X, Loader2, BookOpen, PenLine, Globe, Flag, Key, MapPin, Route as RouteIcon, Clock, Tag, Trash2, GitBranch, Camera, KeyRound, ShieldAlert, Wand2 } from "lucide-react";
import { toast } from "sonner";
import CardMediaToggle from "@/components/CardMediaToggle";
import FirstUseTip from "@/components/FirstUseTip";
import { TIPS } from "@/lib/tips";
import SpriteVignette from "@/components/SpriteVignette";
import SpotlightPills from "@/components/SpotlightPills";
import RarityBadge from "@/components/RarityBadge";
import SignUpNudge from "@/components/SignUpNudge";
import api, { mediaUrl, moderationReject } from "@/lib/api";
import { FieldError } from "@/components/FieldError";
import CardCredit from "@/components/CardCredit";
import ReactionBar from "@/components/ReactionBar";
import CommentsSection from "@/components/CommentsSection";
import ReportDialog from "@/components/ReportDialog";
import MediaPopout from "@/components/MediaPopout";
import { vehicleFilename } from "@/lib/download";
import ShareImageButton from "@/components/ShareImageButton";
import ScanPhotoButton from "@/components/ScanPhotoButton";
import ArtStyleTag from "@/components/ArtStyleTag";
import ScannedTag from "@/components/ScannedTag";
import RelativeDate from "@/components/RelativeDate";
import ShareSpriteButton from "@/components/ShareSpriteButton";
import { VehicleTraitChips, VehicleTraitSelector } from "@/components/VehicleTraits";
import KindPills from "@/components/KindPills";
import VisibilityPicker, { VEHICLE_VISIBILITY_HINTS } from "@/components/VisibilityPicker";
import { formatDistance, formatDuration } from "@/lib/routeUtils";
import { formatColorLivery, formatTrim, placeLabelFromAddress } from "@/lib/mapUtils";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { useSettings } from "@/context/SettingsContext";
import useOverlayMotion from "@/hooks/useOverlayMotion";
import RenderSheet from "@/components/RenderSheet";
import useFlipClass from "@/lib/useFlipClass";
import { openDialog } from "@/lib/openDialog";
import useBackClose from "@/hooks/useBackClose";

function Spec({ label, value, testid, Icon, accent }) {
  return (
    <div
      data-testid={testid}
      className={`card-cozy relative p-3 ${Icon ? "pr-9" : ""} ${accent ? "border-primary border-l-4 ring-2 ring-primary/25" : ""}`}
    >
      {Icon && <Icon data-testid={testid ? `${testid}-icon` : undefined} className="absolute right-3 top-3 h-4 w-4 text-primary/90" />}
      <p className="font-vt323 text-[14px] uppercase tracking-wider text-primary">{label}</p>
      <p className="mt-1 font-fredoka text-sm font-semibold text-foreground">{value}</p>
    </div>
  );
}

export default function VehicleInfoOverlay({ records, startId, originRect = null, spotlight = {}, focusComments = false, onClose: closeNow, onNotesSaved, onOwnedSaved, onTraitsSaved, onSpriteSaved, onRecordScanned, onDelete }) {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { fireThemeEvent } = useSettings();
  const confirm = useConfirm();
  const { openRoute } = useRouteDrawer();
  const isGuest = user?.is_guest;
  const startIdx = Math.max(0, records.findIndex((r) => r.id === startId));
  const [index] = useState(startIdx);
  // Phones get a bottom drawer (like routes and events); larger screens the full-screen overlay.
  const [asDrawer] = useState(() => window.matchMedia("(max-width: 767px)").matches);
  const { ref: motionRef, close: onClose } = useOverlayMotion(asDrawer ? null : originRect, closeNow);
  useBackClose(true, onClose);

  // Reading a vehicle's info/specs is a signal toward the "Blueprint" secret theme.
  useEffect(() => {
    fireThemeEvent?.("specs_view");
  }, [fireThemeEvent]);
  const item = records[index];
  const flags = item ? spotlight[item.id] : null;
  // Community visitors get the same page, read-only, with hearts, comments and reporting.
  const isOwner = Boolean(item) && (!item.user_id || item.user_id === user?.user_id);
  const canEdit = isOwner && !isGuest;
  const canAdminDelete = !isOwner && Boolean(user?.is_admin) && !isGuest;
  const canReport = !isOwner && Boolean(user) && !isGuest;
  const [showReport, setShowReport] = useState(false);
  const [fullImage, setFullImage] = useState(false);
  useBackClose(fullImage, () => setFullImage(false));
  useBackClose(showReport, () => setShowReport(false));
  const commentsRef = useRef(null);
  useEffect(() => {
    if (!focusComments) return undefined;
    const t = setTimeout(() => commentsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 450);
    return () => clearTimeout(t);
  }, [focusComments]);

  // Reverse-geocode the spot's coords to a place name (coords are stored, not the
  // address). Reset + re-fetch whenever the carousel moves to another vehicle.
  const [spotPlace, setSpotPlace] = useState(null);
  useEffect(() => {
    setSpotPlace(null);
    const lat = item?.lat;
    const lng = item?.lng;
    if (lat == null || lng == null) return;
    let cancelled = false;
    api
      .get("/geo/reverse", { params: { lat, lng } })
      .then(({ data }) => {
        if (cancelled) return;
        const name = placeLabelFromAddress(data.address);
        if (name) setSpotPlace(name);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [item?.id, item?.lat, item?.lng]);

  // Guests: sign-up intent flow (mirrors SignUpNudge) for the locked encyclopedia CTA.
  const signUp = useCallback(async () => {
    localStorage.setItem("pg-signup-intent", "1");
    await logout();
    navigate("/login?mode=register");
  }, [logout, navigate]);

  // How many distinct generations of THIS make+model the user has collected.
  const generationsCollected = useMemo(() => {
    if (!item) return 0;
    const mk = (item.make || "").trim().toLowerCase();
    const md = (item.model || "").trim().toLowerCase();
    if (!mk || !md) return 0;
    const set = new Set();
    for (const r of records) {
      if (r.collected === false) continue;
      if ((r.make || "").trim().toLowerCase() !== mk) continue;
      if ((r.model || "").trim().toLowerCase() !== md) continue;
      const g = (r.year_range || "").trim().toLowerCase();
      if (g) set.add(g);
    }
    return set.size;
  }, [item, records]);

  const effectiveSprite = item?.sprite_image;
  const hasSprite = Boolean(effectiveSprite);
  const [mode, setMode] = useState(hasSprite ? "sprite" : "photo");
  const [renderOpen, setRenderOpen] = useState(false);
  const flipCls = useFlipClass(mode);
  const canRender = !hasSprite && canEdit && Boolean(onSpriteSaved) && Boolean(item?.original_image) && item?.vehicle_type !== "None";
  const [info, setInfo] = useState(null); // null = loading
  const [infoRetry, setInfoRetry] = useState(0);
  const [blurb, setBlurb] = useState(null); // null = loading, "" = none, text = show
  const blurbCache = useRef({});
  const [noteText, setNoteText] = useState(item?.notes || "");
  const [savingNote, setSavingNote] = useState(false);
  const [noteErr, setNoteErr] = useState("");
  // Notes written while they were owner-only stay private until the owner saves them again.
  const [legacyNote, setLegacyNote] = useState(false);
  // "idle" | "loading" | "failed": the editor stays read-only until the earlier note is shown.
  const [legacyState, setLegacyState] = useState("idle");
  const [legacyRetry, setLegacyRetry] = useState(0);
  const [savingOwned, setSavingOwned] = useState(false);
  const [savingVis, setSavingVis] = useState(false);
  const [traitDraft, setTraitDraft] = useState(item?.traits || []);
  const [savingTraits, setSavingTraits] = useState(false);
  const cache = useRef({});


  // Reset image mode + notes draft when the vehicle changes.
  useEffect(() => {
    setMode(item?.sprite_image ? "sprite" : "photo");
    setRenderOpen(false);
    setNoteText(item?.notes || "");
    setTraitDraft(item?.traits || []);
  }, [index]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    setLegacyNote(false);
    setLegacyState("idle");
    if (!canEdit || !item?.legacy_note || item.notes) return undefined;
    let cancelled = false;
    setLegacyState("loading");
    api.get(`/garage/${item.id}/legacy-note`).then(({ data }) => {
      if (cancelled) return;
      setLegacyState("idle");
      if (!data.notes) return;
      setLegacyNote(true);
      setNoteText(data.notes);
    }).catch(() => !cancelled && setLegacyState("failed"));
    return () => { cancelled = true; };
  }, [item?.id, item?.legacy_note, canEdit, legacyRetry]); // eslint-disable-line react-hooks/exhaustive-deps

  // Fetch (and cache) AI vehicle info for the current make/model/year.
  useEffect(() => {
    if (!item) return;
    // Toy and real versions have separate entries, so the kind is part of the key.
    const kind = item.is_toy ? "toy" : item.is_fictional ? "fictional" : "real";
    const key = `${kind}|${item.make}|${item.model}|${item.year || ""}|${item.trim || ""}|${item.generation || ""}|${item.year_range || ""}`.toLowerCase();
    if (cache.current[key]) {
      setInfo(cache.current[key]);
      return;
    }
    setInfo(null);
    let cancelled = false;
    api
      .post("/vehicle-info", {
        make: item.make,
        model: item.model,
        year: item.year || "",
        vehicle_type: item.vehicle_type || "Car",
        is_toy: !!item.is_toy,
        is_fictional: !!item.is_fictional,
        trim: item.trim || "",
        generation: item.generation || "",
        year_range: item.year_range || "",
      })
      .then(({ data }) => {
        if (cancelled) return;
        if (!data?.safety_blocked && !data?.load_failed) cache.current[key] = data;
        setInfo(data);
      })
      .catch(() => {
        if (!cancelled) setInfo({ specs: [], summary: "", fun_facts: [], load_failed: true });
      });
    return () => {
      cancelled = true;
    };
  }, [infoRetry, item?.make, item?.model, item?.year, item?.trim, item?.generation, item?.year_range, item?.vehicle_type, item?.is_toy, item?.is_fictional]); // eslint-disable-line react-hooks/exhaustive-deps

  // Routes driven in this specific vehicle.
  const [routes, setRoutes] = useState(null);
  const [routesFailed, setRoutesFailed] = useState(false);
  const [routesRetry, setRoutesRetry] = useState(0);
  useEffect(() => {
    if (!item?.id) return;
    setRoutes(null);
    setRoutesFailed(false);
    let cancelled = false;
    api
      .get(`/routes/for-vehicle/${item.id}`)
      .then(({ data }) => !cancelled && setRoutes(data))
      .catch(() => !cancelled && setRoutesFailed(true));
    return () => {
      cancelled = true;
    };
  }, [item?.id, routesRetry]);

  // Per-vehicle descriptive paragraph (about this specific scanned vehicle).
  // Pure addition — rendered above the generic make/model summary.
  useEffect(() => {
    if (!item?.id) {
      setBlurb("");
      return;
    }
    // Combined at scan time — use the blurb already on the record (no extra call).
    if (item.vehicle_blurb || !isOwner) {
      setBlurb(item.vehicle_blurb || "");
      return;
    }
    // Fallback for legacy records scanned before the blurb existed.
    if (blurbCache.current[item.id] !== undefined) {
      setBlurb(blurbCache.current[item.id]);
      return;
    }
    setBlurb(null);
    let cancelled = false;
    api
      .get(`/garage/${item.id}/blurb`)
      .then(({ data }) => {
        if (cancelled) return;
        const b = data.blurb || "";
        blurbCache.current[item.id] = b;
        setBlurb(b);
      })
      .catch(() => {
        if (cancelled) return;
        blurbCache.current[item.id] = "";
        setBlurb("");
      });
    return () => {
      cancelled = true;
    };
    // Re-run only when the vehicle changes; item.vehicle_blurb is read as an initial value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item?.id]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape" && !openDialog()) onClose();
    };
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [onClose]);

  if (!item) return null;

  const src = mediaUrl(
    mode === "sprite" && hasSprite ? effectiveSprite : item.original_image
  );
  const colorLivery = formatColorLivery(item);
  const trimText = formatTrim(item);
  // Photo-based (recognized) values are authoritative in the overlay.
  const bodyType = (() => {
    const b = String(item?.body_type || "").trim();
    return b && !["unknown", "n/a", "na", "none", "null"].includes(b.toLowerCase()) ? b : null;
  })();
  const genLabel = String(item?.generation || info?.generation || "").trim();
  const rangeLabel = String(item?.year_range || info?.year_range || "").trim();
  // Drop the encyclopedia's generic "Body style" spec — the recognized body_type wins.
  const filteredSpecs = (info?.specs || []).filter(
    (s) => !["body style", "body type", "bodystyle"].includes(String(s?.label || "").trim().toLowerCase())
  );

  const noteLocked = legacyState !== "idle";
  const noteDirty = legacyNote || noteText.trim() !== (item.notes || "").trim();
  const saveNote = async () => {
    if (noteLocked) return;
    setSavingNote(true);
    setNoteErr("");
    try {
      const { data } = await api.put(`/garage/${item.id}/notes`, { notes: noteText });
      onNotesSaved?.(item.id, data.notes);
      setLegacyNote(false);
      toast.success("Notes saved");
    } catch (e) {
      const m = moderationReject(e);
      if (m) setNoteErr(m.message);
      else toast.error("Couldn't save your notes. Please try again.");
    } finally {
      setSavingNote(false);
    }
  };

  const savedTraits = item.traits || [];
  const traitDirty =
    JSON.stringify([...traitDraft].sort()) !== JSON.stringify([...savedTraits].sort());
  const saveTraits = async () => {
    setSavingTraits(true);
    try {
      const { data } = await api.put(`/garage/${item.id}/notes`, { traits: traitDraft });
      onTraitsSaved?.(item.id, data.traits);
      toast.success("Traits saved");
    } catch {
      toast.error("Couldn't save your traits. Please try again.");
    } finally {
      setSavingTraits(false);
    }
  };

  const saveVisibility = async (visibility) => {
    if (visibility === (item.visibility || "public")) return;
    setSavingVis(true);
    try {
      const { data } = await api.put(`/garage/${item.id}/visibility`, { visibility });
      onRecordScanned?.({ id: item.id, visibility: data.visibility });
    } catch {
      toast.error("Couldn't change who can see this. Please try again.");
    } finally {
      setSavingVis(false);
    }
  };

  const toggleOwned = async () => {
    setSavingOwned(true);
    try {
      const { data } = await api.put(`/garage/${item.id}/owned`, { owned: !item.owned });
      onOwnedSaved?.(item.id, data.owned);
      toast.success(data.owned ? "Marked as owned" : "Removed owned mark");
    } catch {
      toast.error("Couldn't update ownership. Please try again.");
    } finally {
      setSavingOwned(false);
    }
  };

  return createPortal(
    <>
    {asDrawer && (
      <div data-testid="vehicle-info-backdrop" onClick={onClose} className="fixed inset-0 z-[1999] bg-black/70 animate-in fade-in duration-200" />
    )}
    <div
      ref={motionRef}
      data-testid="vehicle-info-overlay"
      role="dialog"
      aria-modal="true"
      aria-label={`${item.make || ""} ${item.model || ""} details`.trim()}
      data-no-ptr
      className={asDrawer
        ? "fixed inset-x-0 bottom-0 z-[2000] max-h-[92vh] touch-pan-y overflow-y-auto overflow-x-hidden overscroll-contain rounded-t-[20px] border-2 border-b-0 border-border bg-background animate-in slide-in-from-bottom duration-300"
        : "fixed inset-0 z-[2000] touch-pan-y overflow-y-auto overflow-x-hidden overscroll-x-none bg-background/95 backdrop-blur-sm animate-in fade-in duration-200"}
    >
      {asDrawer && (
        <div data-testid="vehicle-info-handle" className="sticky top-0 z-10 flex items-center justify-center bg-background pb-1 pt-3">
          <div className="h-2 w-[100px] rounded-full bg-muted" />
          <button type="button" data-testid="info-sr-close" onClick={onClose}
            className="sr-only focus:not-sr-only focus:absolute focus:right-3 focus:top-2 focus:rounded-full focus:bg-muted focus:px-3 focus:py-1.5 focus:font-fredoka focus:text-sm">
            Close
          </button>
        </div>
      )}
      {/* Close */}
      {!asDrawer && <button
        data-testid="info-close-btn"
        onClick={onClose}
        title="Close"
        className="fixed right-4 top-4 z-[2100] flex h-11 w-11 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
      >
        <X className="h-5 w-5" />
      </button>}

      <div className={`mx-auto max-w-3xl px-5 pb-10 sm:px-8 ${asDrawer ? "pt-1" : "pt-10"}`}>
        {/* Media */}
        <div className={asDrawer ? "mt-2" : "mt-6"}>
        {/* Image (full, nothing cut off) */}
        <div className="relative flex items-center justify-center rounded-2xl border-2 border-border bg-muted p-2">
          <button type="button" data-testid="info-image-open" onClick={() => setFullImage(true)}
            aria-label="View full size" className="block cursor-zoom-in rounded-xl">
            <img
              key={`${index}-${mode}`}
              src={src}
              alt={`${item.make} ${item.model}`}
              data-testid="info-image"
              className={`max-h-[62vh] w-auto max-w-full rounded-xl object-contain ${flipCls}`}
            />
          </button>
          {mode === "sprite" && hasSprite && <SpriteVignette className="rounded-2xl" testid="info-vignette" />}
          {mode === "sprite" && <ArtStyleTag item={item} testid="info-art-style" className="absolute bottom-4 left-4" />}
          {hasSprite && (
            <div className="absolute left-4 top-4">
              <CardMediaToggle mode={mode} setMode={setMode} testid="info-toggle" />
            </div>
          )}
        </div>

        {item.scanned === false && canEdit && onRecordScanned && item.original_image && (
          <div className="mt-3"><ScanPhotoButton key={item.id} item={item} onScanned={onRecordScanned} /></div>
        )}

        {canEdit && (item.original_image || hasSprite) && (
          <div className="mt-3 flex flex-wrap items-center gap-2" data-testid="info-save-row">
            {canRender && (
              <button
                type="button"
                data-testid="info-render-open-btn"
                onClick={() => setRenderOpen(true)}
                className="btn-pill-cozy gap-2 border-primary bg-primary px-4 py-2 text-sm text-primary-foreground hover:bg-primary/90"
              >
                <Wand2 className="h-4 w-4" /> Render artwork
              </button>
            )}
            {hasSprite && (
              <ShareSpriteButton
                recordId={item.id}
                make={item.make}
                model={item.model}
                label="Share artwork"
                testid="info-share-btn"
              />
            )}
            {item.original_image && (
              <ShareImageButton
                src={mediaUrl(item.original_image)}
                filename={vehicleFilename(item, "photo", "jpg")}
                label="Share photo"
                testid="info-share-photo-btn"
              />
            )}
          </div>
        )}

        {canEdit && <FirstUseTip id="vehicle_info" {...TIPS.vehicle_info} className="mt-4" />}

        </div>

        {/* Make / model */}
        <h1
          data-testid="info-title"
          className="mt-8 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl"
        >
          {item.make} <span className="text-primary">{item.model}</span>
        </h1>

        {/* Year */}
        <p data-testid="info-year" className="mt-1 font-vt323 text-xl uppercase tracking-widest text-secondary">
          {item.year || "Year unknown"}
          {colorLivery && (
            <span data-testid="info-color" className="text-muted-foreground"> · {colorLivery}</span>
          )}
          {trimText && (
            <span data-testid="info-trim" className="text-muted-foreground"> · {trimText}</span>
          )}
        </p>

        {/* Generation bar — directly below year/color/trim */}
        {(genLabel || rangeLabel || generationsCollected >= 2) && (
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {(genLabel || rangeLabel) && (
              <span data-testid="info-generation" className="inline-block rounded-full border-2 border-border bg-card px-3 py-1 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
                {[genLabel, rangeLabel].filter(Boolean).join(" · ")}
              </span>
            )}
            {generationsCollected >= 2 && (
              <span data-testid="info-generations-collected" className="inline-flex items-center gap-1.5 rounded-full border-2 border-primary/50 bg-primary/10 px-3 py-1 font-vt323 text-[13px] uppercase tracking-wider text-primary">
                <GitBranch className="h-3.5 w-3.5" />{`${generationsCollected} generations collected`}
              </span>
            )}
          </div>
        )}

        <p data-testid="info-spotted" className="mt-2 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
          Spotted{" "}
          <RelativeDate
            iso={item.spotted_at || item.created_at}
            testid="info-spotted-date"
            className="text-secondary hover:text-foreground"
          />
          {spotPlace && (
            <>
              {" · "}
              <span
                role="button"
                tabIndex={0}
                data-testid="info-spotted-place"
                title="See this spot on the map"
                onClick={(e) => {
                  e.stopPropagation();
                  navigate(`/map?lat=${item.lat}&lng=${item.lng}&id=${item.id}`);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    navigate(`/map?lat=${item.lat}&lng=${item.lng}&id=${item.id}`);
                  }
                }}
                className="inline-flex cursor-pointer items-center gap-1 text-foreground hover:text-primary hover:underline"
              >
                <MapPin className="h-3.5 w-3.5 text-primary" />
                {item.location_precision === "obscured" ? "near " : ""}{spotPlace}
              </span>
            </>
          )}
        </p>

        {(flags?.rarity || item.is_toy || item.is_fictional || item.scanned !== false || (flags && (flags.rarest || flags.top_liked))) && (
          <div className="mt-3 flex flex-wrap items-center gap-2" data-testid="info-rarity">
            <KindPills item={item} testid="info-kind" />
            <ScannedTag item={item} testid="info-scanned-tag" />
            {flags?.rarity && (
              <RarityBadge rarity={flags.rarity} size="md" testid="info-rarity-badge" />
            )}
            {flags && (flags.rarest || flags.top_liked) && (
              <SpotlightPills rarest={flags.rarest} topLiked={flags.top_liked} rarestRank={flags.rarest_rank} lovedRank={flags.loved_rank} vehicleId={item.id} testidPrefix="info" onNavigate={closeNow} />
            )}
          </div>
        )}

        {isGuest && (
          <SignUpNudge
            testid="vehicle-info-nudge"
            className="mt-4"
            message="Sign up to collect your own vehicles, mark them as owned, add notes & traits, and share your artworks."
          />
        )}

        {/* This specific vehicle — descriptive paragraph (above the generic summary) */}
        {blurb === null ? (
          <div className="mt-8 flex items-center gap-2 font-nunito text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" /> Describing this vehicle…
          </div>
        ) : blurb ? (
          <p
            data-testid="info-vehicle-blurb"
            className="mt-8 border-l-4 border-primary/60 pl-4 font-nunito text-base italic leading-relaxed text-foreground"
          >
            {blurb}
          </p>
        ) : null}

        {/* Summary */}
        {info && info.summary && (
          <p
            data-testid="info-summary"
            className="mt-6 font-nunito text-base leading-relaxed text-foreground"
          >
            {info.summary}
          </p>
        )}

        {/* Spec chips — recognized Body Style first, then encyclopedia specs */}
        <div className="mt-6">
          {(bodyType || filteredSpecs.length > 0) && (
            <div
              data-testid="info-specs"
              className="grid grid-cols-2 gap-3 sm:grid-cols-3"
            >
              {bodyType && <Spec testid="info-body-style" label="Body Style" value={bodyType} Icon={Camera} accent />}
              {filteredSpecs.map((s) => (
                <Spec key={s.label} label={s.label} value={s.value} />
              ))}
            </div>
          )}
          {info === null && (
            <div className={`flex items-center gap-2 font-nunito text-sm text-muted-foreground ${bodyType ? "mt-3" : ""}`}>
              <Loader2 className="h-4 w-4 animate-spin" /> Looking up the details…
            </div>
          )}
          {info?.guest_locked && (
            <div
              data-testid="info-guest-locked"
              className={`card-cozy flex flex-col gap-3 border-l-4 border-primary/60 p-4 ${bodyType ? "mt-4" : ""}`}
            >
              <div className="flex items-start gap-3">
                <BookOpen className="mt-0.5 h-5 w-5 flex-shrink-0 text-primary" />
                <p className="font-nunito text-sm leading-relaxed text-foreground">
                  Full specs, summary and Garage Lore for this ride are put together
                  just for signed-in drivers. Create a free account to unlock the
                  complete encyclopedia entry.
                </p>
              </div>
              <button
                data-testid="info-guest-locked-signup-btn"
                onClick={signUp}
                className="btn-primary-cozy self-start px-4 py-2 text-xs"
              >
                Create free account
              </button>
            </div>
          )}
          {info?.safety_blocked && (
            <div
              data-testid="info-safety-blocked"
              className={`card-cozy flex items-start gap-3 border-l-4 border-primary/60 p-4 ${bodyType ? "mt-4" : ""}`}
            >
              <ShieldAlert className="mt-0.5 h-5 w-5 flex-shrink-0 text-primary" />
              <p className="font-nunito text-sm leading-relaxed text-foreground">
                {info.safety_unavailable
                  ? "Our safety check is temporarily unavailable, so this encyclopedia entry wasn't saved. Please try again in a moment."
                  : "The details written for this ride didn't pass our safety check, so they weren't saved. Try opening it again later."}
              </p>
            </div>
          )}
          {info?.load_failed && (
            <div data-testid="info-load-failed" className={`card-cozy flex flex-col gap-3 border-l-4 border-primary/60 p-4 ${bodyType ? "mt-4" : ""}`}>
              <p className="font-nunito text-sm leading-relaxed text-foreground">Couldn't load this vehicle's specs and Garage Lore just now.</p>
              <button data-testid="info-load-retry" onClick={() => setInfoRetry((n) => n + 1)} className="btn-ghost-cozy self-start px-4 py-2 text-xs">Try again</button>
            </div>
          )}
          {info?.key_required && (
            <div
              data-testid="info-key-required"
              className={`card-cozy flex flex-col gap-3 border-l-4 border-primary/60 p-4 ${bodyType ? "mt-4" : ""}`}
            >
              <div className="flex items-start gap-3">
                <KeyRound className="mt-0.5 h-5 w-5 flex-shrink-0 text-primary" />
                <p className="font-nunito text-sm leading-relaxed text-foreground">
                  Nobody has looked up this ride yet. Add your own Gemini API key to write its
                  encyclopedia entry — once it's written, everyone can read it.
                </p>
              </div>
              <button
                data-testid="info-key-required-add-btn"
                onClick={() => navigate("/settings#ai-key")}
                className="btn-primary-cozy self-start px-4 py-2 text-xs"
              >
                Add my key
              </button>
            </div>
          )}
          {info !== null && filteredSpecs.length > 0 && (
            <p data-testid="info-specs-caption" className="mt-3 font-nunito text-xs italic leading-relaxed text-muted-foreground">
              Reference figures typical for {genLabel ? `the ${genLabel} generation` : "this model"}
              {bodyType ? " — Body Style is read from your photo." : "."}
            </p>
          )}
        </div>

        {/* Garage Lore */}
        {info && info.fun_facts.length > 0 && (
          <div className="mt-10">
            <div className="mb-4 flex items-center gap-2">
              <BookOpen className="h-5 w-5 text-primary" />
              <h2 className="font-fredoka text-2xl font-bold text-foreground">Garage Lore</h2>
            </div>
            <div data-testid="info-fun-facts" className="flex flex-col gap-3">
              {info.fun_facts.map((f, i) => (
                <div key={f} className="card-cozy flex gap-3 p-4">
                  <span className="font-vt323 text-2xl leading-none text-primary">{i + 1}</span>
                  <p className="font-nunito text-sm leading-relaxed text-foreground">{f}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Traits — vehicle character tags (owner-editable), below lore / above notes */}
        {!canEdit ? (
          savedTraits.length ? (
            <div className="mt-10" data-testid="info-traits">
              <div className="mb-3 flex items-center gap-2">
                <Tag className="h-4 w-4 text-secondary" />
                <span className="font-vt323 text-[14px] uppercase tracking-widest text-secondary">Traits</span>
              </div>
              <VehicleTraitChips traits={savedTraits} />
            </div>
          ) : null
        ) : (
          <div className="mt-10" data-testid="info-traits">
            <div className="mb-3 flex items-center gap-2">
              <Tag className="h-4 w-4 text-secondary" />
              <span className="font-vt323 text-[14px] uppercase tracking-widest text-secondary">Traits</span>
            </div>
            <VehicleTraitSelector
              value={traitDraft}
              onChange={setTraitDraft}
              vehicleType={item.vehicle_type}
              toy={!!item.is_toy}
            />
            {traitDirty && (
              <button
                data-testid="info-traits-save"
                onClick={saveTraits}
                disabled={savingTraits}
                className="btn-primary-cozy mt-3 inline-flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-50"
              >
                {savingTraits && <Loader2 className="h-4 w-4 animate-spin" />} Save traits
              </button>
            )}
          </div>
        )}

        {routesFailed && (
          <div data-testid="vehicle-routes-error" className="card-cozy mt-8 flex flex-col gap-3 border-l-4 border-primary/60 p-4">
            <p className="font-nunito text-sm leading-relaxed text-foreground">Couldn&apos;t load routes.</p>
            <button type="button" data-testid="vehicle-routes-retry" onClick={() => setRoutesRetry((n) => n + 1)} className="btn-ghost-cozy self-start px-4 py-2 text-xs">Try again</button>
          </div>
        )}
        {routes && routes.length > 0 && (
          <div className="mt-8" data-testid="vehicle-routes-section">
            <h3 className="mb-3 flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
              <RouteIcon className="h-5 w-5 text-primary" />
              {routes.length === 1 ? "Drove this route" : `Drove these ${routes.length} routes`}
            </h3>
            <div className="flex flex-col gap-2">
              {routes.map((r) => (
                <button
                  key={r.id}
                  data-testid={`vehicle-route-${r.id}`}
                  onClick={() => {
                    closeNow();
                    openRoute(r.id, { from: "/garage?tab=routes" });
                  }}
                  className="flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-card px-4 py-3 text-left transition-transform hover:-translate-y-0.5"
                >
                  <span className="min-w-0">
                    <span className="block truncate font-fredoka text-sm font-semibold text-foreground">
                      {r.name}
                    </span>
                    <RelativeDate
                      iso={r.driven_at || r.created_at}
                      dateOnly
                      testid={`vehicle-route-date-${r.id}`}
                      className="font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground hover:text-foreground"
                    />
                  </span>
                  <span className="flex shrink-0 items-center gap-2 font-vt323 text-[11px] uppercase tracking-wider text-primary">
                    <RouteIcon className="h-3.5 w-3.5" /> {formatDistance(r.distance_km)}
                    {r.duration_sec != null && (
                      <>
                        <Clock className="h-3.5 w-3.5" /> {formatDuration(r.duration_sec)}
                      </>
                    )}
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Notes — follow the vehicle's visibility, like route notes */}
        {!canEdit ? (
          item.notes ? (
            <div className="mt-10" data-testid="info-notes-section">
              <div className="mb-4 flex items-center gap-2">
                <PenLine className="h-5 w-5 text-primary" />
                <h2 className="font-fredoka text-2xl font-bold text-foreground">Notes</h2>
              </div>
              <p data-testid="info-notes-readonly" className="whitespace-pre-line rounded-xl border-2 border-border bg-card p-4 font-nunito text-sm leading-relaxed text-foreground">
                {item.notes}
              </p>
            </div>
          ) : null
        ) : (
          <div className="mt-10" data-testid="info-notes-section">
            <div className="mb-4 flex items-center gap-2">
              <PenLine className="h-5 w-5 text-primary" />
              <h2 className="font-fredoka text-2xl font-bold text-foreground">Notes</h2>
            </div>
            <div
              data-testid="info-notes-privacy"
              className="mb-3 inline-flex items-center gap-1.5 rounded-full border-2 border-border bg-muted px-2.5 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground"
            >
              <Globe className="h-3 w-3" /> Public unless this vehicle is set to Private
            </div>
            {legacyState === "failed" && (
              <div data-testid="info-notes-legacy-error" className="card-cozy mb-3 flex flex-col gap-3 border-l-4 border-primary/60 p-4">
                <p className="font-nunito text-sm leading-relaxed text-foreground">Couldn&apos;t load your earlier note.</p>
                <button type="button" data-testid="info-notes-legacy-retry" onClick={() => setLegacyRetry((n) => n + 1)} className="btn-ghost-cozy self-start px-4 py-2 text-xs">Try again</button>
              </div>
            )}
            {legacyNote && (
              <p data-testid="info-notes-legacy" className="mb-3 font-nunito text-xs text-muted-foreground">
                You wrote this note when notes were only visible to you, so it stays hidden until you save it.
              </p>
            )}
            <textarea
              data-testid="info-notes-input"
              value={noteText}
              readOnly={noteLocked}
              onChange={(e) => { setNoteText(e.target.value); setNoteErr(""); }}
              maxLength={1000}
              rows={4}
              placeholder="Where you spotted it, a memory, mods, why it caught your eye…"
              className="w-full resize-y rounded-xl border-2 border-border bg-card p-4 font-nunito text-sm leading-relaxed text-foreground outline-none transition-colors focus:border-primary"
            />
            <FieldError testid="info-notes-error" message={noteErr} appeal={{ field: "notes", text: noteText, context: "Vehicle notes" }} />
            <div className="mt-3 flex items-center justify-between gap-3">
              <span className="font-nunito text-xs text-muted-foreground">
                {noteText.length}/1000
              </span>
              <button
                data-testid="info-notes-save"
                onClick={saveNote}
                disabled={!noteDirty || savingNote || noteLocked}
                className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5 disabled:opacity-50"
              >
                {savingNote && <Loader2 className="h-4 w-4 animate-spin" />} Save notes
              </button>
            </div>
          </div>
        )}

        {/* Hearts + comments — the same thread in Community and the Garage */}
        <section ref={commentsRef} data-testid="info-comments" className="mt-10 scroll-mt-6 border-t-2 border-dashed border-border pt-6">
          {(!isOwner || item.reactions) && (
            <div className="mb-4 flex items-center justify-between gap-3">
              {!isOwner ? (
                <CardCredit userId={item.user_id} name={item.user_name} picture={item.user_picture}
                  frame={item.user_avatar_frame} testid="info-credit" />
              ) : <span />}
              {item.reactions && (
                <ReactionBar targetType="vehicle" targetId={item.id} counts={item.reactions}
                  myReaction={item.my_reaction} ownerId={item.user_id} testidPrefix="info" />
              )}
            </div>
          )}
          {!isGuest || !isOwner ? <CommentsSection targetType="vehicle" targetId={item.id} /> : null}
        </section>

        {/* Your controls (owner only) — same place on every info page */}
        <section data-testid="info-controls" className="mt-8 border-t-2 border-dashed border-border pt-6">
        {canEdit && (
          <div className="mt-4" data-testid="info-visibility-section">
            <p className="mb-2 font-fredoka text-sm font-semibold text-foreground">Who can see this vehicle</p>
            <VisibilityPicker
              value={item.visibility || "public"}
              onChange={saveVisibility}
              hints={VEHICLE_VISIBILITY_HINTS}
              disabled={savingVis}
              testid="info-visibility"
            />
          </div>
        )}

        {/* Owned toggle + View on map */}
        <div className="mt-4 flex flex-wrap items-center gap-3">
          {isOwner && <button
            data-testid="info-owned-toggle"
            onClick={toggleOwned}
            disabled={savingOwned || isGuest}
            title={isGuest ? "Available after signing up" : undefined}
            className={`btn-toggle-cozy gap-2 px-4 py-2 text-sm disabled:pointer-events-none disabled:opacity-50${item.owned ? " is-on" : ""}`}
          >
            {savingOwned ? <Loader2 className="h-4 w-4 animate-spin" /> : <Key className="h-4 w-4" />}
            {item.owned ? "Owned" : "Mark as owned"}
          </button>}
          {item.lat != null && item.lng != null && (
            <button
              data-testid="info-view-map"
              onClick={() => {
                closeNow();
                navigate(`/map?lat=${item.lat}&lng=${item.lng}&id=${item.id}`);
              }}
              className="btn-pill-cozy gap-2 px-4 py-2 text-sm"
            >
              <MapPin className="h-4 w-4 text-primary" /> View on map
            </button>
          )}
          {item.has_encyclopedia && (
            <button
              data-testid="info-encyclopedia-btn"
              onClick={() => {
                closeNow();
                navigate(`/encyclopedia/model/${encodeURIComponent(`${item.make}|${item.model}`.toLowerCase())}`);
              }}
              className="btn-pill-cozy gap-2 px-4 py-2 text-sm"
            >
              <BookOpen className="h-4 w-4 text-primary" /> Encyclopedia entry
            </button>
          )}
          {canReport && (
            <button data-testid="info-report-btn" onClick={() => setShowReport(true)} className="btn-ghost-cozy gap-2 px-4 py-2 text-sm">
              <Flag className="h-4 w-4" /> Report
            </button>
          )}
          {(canEdit || canAdminDelete) && onDelete && (
            <button
              data-testid="info-delete-btn"
              onClick={async () => {
                const ok = await confirm(isOwner ? {
                  title: "Remove this vehicle?",
                  description: `${item.make} ${item.model} will be removed from your garage. This can't be undone.`,
                  confirmText: "Remove",
                } : {
                  title: "Delete this vehicle? (admin)",
                  description: `${item.make} ${item.model} will be permanently deleted from ${item.user_name || "this driver"}'s garage. This can't be undone.`,
                  confirmText: "Delete",
                  destructive: true,
                  holdToConfirm: true,
                });
                if (ok) {
                  onDelete(item.id);
                  closeNow();
                }
              }}
              className="btn-danger-cozy flex items-center gap-1.5 px-4 py-2 text-sm"
            >
              <Trash2 className="h-4 w-4" /> {isOwner ? "Delete" : "Delete (admin)"}
            </button>
          )}
        </div>

        </section>

        <div className="h-6" />
      </div>
    </div>

    <MediaPopout item={item} open={fullImage} onClose={() => setFullImage(false)} mode={mode} setMode={setMode} />
    <ReportDialog
      open={showReport}
      onClose={() => setShowReport(false)}
      targetType="vehicle"
      targetId={item.id}
      targetLabel={[item.make, item.model].filter(Boolean).join(" ")}
    />
    {renderOpen && (
      <RenderSheet
        item={item}
        onClose={() => setRenderOpen(false)}
        onSpriteSaved={(id, sprite, style) => { onSpriteSaved(id, sprite, style); setMode("sprite"); }}
      />
    )}
    </>,
    document.body
  );
}
