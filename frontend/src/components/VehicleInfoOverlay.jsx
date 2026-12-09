import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { createPortal } from "react-dom";
import { X, ChevronLeft, ChevronRight, Loader2, BookOpen, PenLine, Lock, Key, MapPin, Route as RouteIcon, Clock, Tag, Trash2, GitBranch, Camera, KeyRound, Download, Check } from "lucide-react";
import { toast } from "sonner";
import CardMediaToggle from "@/components/CardMediaToggle";
import SpriteVignette from "@/components/SpriteVignette";
import SpotlightPills from "@/components/SpotlightPills";
import RarityBadge from "@/components/RarityBadge";
import SignUpNudge from "@/components/SignUpNudge";
import api, { mediaUrl } from "@/lib/api";
import { downloadImage, vehicleFilename } from "@/lib/download";
import WallpaperSaveButton from "@/components/WallpaperSaveButton";
import MakeSpriteButton from "@/components/MakeSpriteButton";
import ScanPhotoButton from "@/components/ScanPhotoButton";
import ScannedTag from "@/components/ScannedTag";
import RelativeDate from "@/components/RelativeDate";
import SpriteBillingNotice from "@/components/SpriteBillingNotice";
import ShareSpriteButton from "@/components/ShareSpriteButton";
import { VehicleTraitChips, VehicleTraitSelector } from "@/components/VehicleTraits";
import StylePicker from "@/components/StylePicker";
import BackgroundPicker from "@/components/BackgroundPicker";
import { getLastStyle, setLastStyle } from "@/lib/bgRecents";
import { formatDistance, formatDuration } from "@/lib/routeUtils";
import { formatColorLivery, formatTrim, placeLabelFromAddress } from "@/lib/mapUtils";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { useSettings } from "@/context/SettingsContext";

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

export default function VehicleInfoOverlay({ records, startId, spotlight = {}, onClose, onNotesSaved, onOwnedSaved, onTraitsSaved, onSpriteSaved, onRecordScanned, onDelete }) {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { fireThemeEvent } = useSettings();
  const confirm = useConfirm();
  const { openRoute } = useRouteDrawer();
  const isGuest = user?.is_guest;
  const n = records.length;
  const startIdx = Math.max(0, records.findIndex((r) => r.id === startId));
  const [index, setIndex] = useState(startIdx);

  // Reading a vehicle's info/specs is a signal toward the "Blueprint" secret theme.
  useEffect(() => {
    fireThemeEvent?.("specs_view");
  }, [fireThemeEvent]);
  const item = records[index];
  const flags = item ? spotlight[item.id] : null;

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
  const [billingHint, setBillingHint] = useState(false);
  const [renderStyle, setRenderStyle] = useState(item?.art_style || getLastStyle());
  const [renderStyleRef, setRenderStyleRef] = useState(null);
  const [renderStylePrompt, setRenderStylePrompt] = useState("");
  const [renderMode, setRenderMode] = useState("faithful");
  const [renderStrength, setRenderStrength] = useState(60);
  const [renderPalette, setRenderPalette] = useState("original");
  const [renderBg, setRenderBg] = useState({ mode: "default" });
  const [savedKind, setSavedKind] = useState(null); // transient "sprite" | "photo" after a save
  const [info, setInfo] = useState(null); // null = loading
  const [blurb, setBlurb] = useState(null); // null = loading, "" = none, text = show
  const blurbCache = useRef({});
  const [noteText, setNoteText] = useState(item?.notes || "");
  const [savingNote, setSavingNote] = useState(false);
  const [savingOwned, setSavingOwned] = useState(false);
  const [traitDraft, setTraitDraft] = useState(item?.traits || []);
  const [savingTraits, setSavingTraits] = useState(false);
  const cache = useRef({});
  const touchX = useRef(null);

  const prev = useCallback(() => setIndex((i) => (i - 1 + n) % n), [n]);
  const next = useCallback(() => setIndex((i) => (i + 1) % n), [n]);

  // Reset image mode + notes draft when the vehicle changes.
  useEffect(() => {
    setMode(item?.sprite_image ? "sprite" : "photo");
    setBillingHint(false);
    setRenderStyle(item?.art_style || getLastStyle());
    setRenderBg({ mode: "default" });
    setSavedKind(null);
    setNoteText(item?.notes || "");
    setTraitDraft(item?.traits || []);
  }, [index]); // eslint-disable-line react-hooks/exhaustive-deps

  // Fetch (and cache) AI vehicle info for the current make/model/year.
  useEffect(() => {
    if (!item) return;
    // Toy and real versions have separate entries, so the kind is part of the key.
    const kind = String(item.vehicle_type || "").toLowerCase() === "diecast" ? "toy" : "real";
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
        trim: item.trim || "",
        generation: item.generation || "",
        year_range: item.year_range || "",
      })
      .then(({ data }) => {
        if (cancelled) return;
        cache.current[key] = data;
        setInfo(data);
      })
      .catch(() => {
        if (!cancelled) setInfo({ specs: [], summary: "", fun_facts: [] });
      });
    return () => {
      cancelled = true;
    };
  }, [item?.make, item?.model, item?.year, item?.trim, item?.generation, item?.year_range, item?.vehicle_type]); // eslint-disable-line react-hooks/exhaustive-deps

  // Routes driven in this specific vehicle.
  const [routes, setRoutes] = useState(null);
  useEffect(() => {
    if (!item?.id) return;
    setRoutes(null);
    let cancelled = false;
    api
      .get(`/routes/for-vehicle/${item.id}`)
      .then(({ data }) => !cancelled && setRoutes(data))
      .catch(() => !cancelled && setRoutes([]));
    return () => {
      cancelled = true;
    };
  }, [item?.id]);

  // Per-vehicle descriptive paragraph (about this specific scanned vehicle).
  // Pure addition — rendered above the generic make/model summary.
  useEffect(() => {
    if (!item?.id) {
      setBlurb("");
      return;
    }
    // Combined at scan time — use the blurb already on the record (no extra call).
    if (item.vehicle_blurb) {
      setBlurb(item.vehicle_blurb);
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

  // Keyboard navigation.
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
      else if (e.key === "ArrowLeft") prev();
      else if (e.key === "ArrowRight") next();
    };
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [onClose, prev, next]);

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

  const onTouchStart = (e) => (touchX.current = e.touches[0].clientX);
  const onTouchEnd = (e) => {
    if (touchX.current == null) return;
    const dx = e.changedTouches[0].clientX - touchX.current;
    if (dx > 60) prev();
    else if (dx < -60) next();
    touchX.current = null;
  };

  const noteDirty = noteText.trim() !== (item.notes || "").trim();
  const saveNote = async () => {
    setSavingNote(true);
    try {
      const { data } = await api.put(`/garage/${item.id}/notes`, { notes: noteText });
      onNotesSaved?.(item.id, data.notes);
      toast.success("Notes saved");
    } catch {
      toast.error("Couldn't save your notes. Please try again.");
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

  const saveImage = async (src, filename, kind) => {
    const ok = await downloadImage(src, filename);
    if (ok) {
      setSavedKind(kind);
      setTimeout(() => setSavedKind((k) => (k === kind ? null : k)), 2500);
    } else {
      toast.error("Couldn't save the image. Please try again.");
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
    <div
      data-testid="vehicle-info-overlay"
      className="fixed inset-0 z-[2000] overflow-y-auto bg-background/95 backdrop-blur-sm animate-in fade-in duration-200"
      onTouchStart={onTouchStart}
      onTouchEnd={onTouchEnd}
    >
      {/* Close */}
      <button
        data-testid="info-close-btn"
        onClick={onClose}
        title="Close"
        className="fixed right-4 top-4 z-[2100] flex h-11 w-11 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
      >
        <X className="h-5 w-5" />
      </button>

      {/* Nav arrows: fixed on the sides for desktop only */}
      {n > 1 && (
        <>
          <button
            data-testid="info-prev-btn"
            onClick={prev}
            title="Previous"
            className="fixed left-6 top-1/2 z-[2100] hidden h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:scale-95 sm:flex"
          >
            <ChevronLeft className="h-6 w-6" />
          </button>
          <button
            data-testid="info-next-btn"
            onClick={next}
            title="Next"
            className="fixed right-6 top-1/2 z-[2100] hidden h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:scale-95 sm:flex"
          >
            <ChevronRight className="h-6 w-6" />
          </button>
        </>
      )}

      <div className="mx-auto max-w-3xl px-5 pb-28 pt-10 sm:px-8 sm:pb-10">
        {/* Image (full, nothing cut off) */}
        <div className="relative flex items-center justify-center rounded-2xl border-2 border-border bg-muted p-2">
          <img
            key={`${index}-${mode}`}
            src={src}
            alt={`${item.make} ${item.model}`}
            data-testid="info-image"
            className="max-h-[62vh] w-auto max-w-full rounded-xl object-contain animate-in fade-in duration-300"
          />
          {mode === "sprite" && hasSprite && <SpriteVignette className="rounded-2xl" testid="info-vignette" />}
          {hasSprite && (
            <div className="absolute left-4 top-4">
              <CardMediaToggle mode={mode} setMode={setMode} testid="info-toggle" />
            </div>
          )}
        </div>

        {item.scanned === false && !isGuest && onRecordScanned && item.original_image && (
          <div className="mt-3"><ScanPhotoButton key={item.id} item={item} onScanned={onRecordScanned} /></div>
        )}

        {!hasSprite && !isGuest && onSpriteSaved && item.original_image && item.vehicle_type !== "None" && (
          <div className="mt-3 space-y-4" data-testid="info-render-controls">
            <StylePicker value={renderStyle} onChange={(s) => { setRenderStyle(s); if (s !== "custom") setLastStyle(s); }} idPrefix="info-style" styleRef={renderStyleRef} onStyleRefChange={setRenderStyleRef} stylePrompt={renderStylePrompt} onStylePromptChange={setRenderStylePrompt} renderMode={renderMode} onRenderModeChange={setRenderMode} strength={renderStrength} onStrengthChange={setRenderStrength} paletteSource={renderPalette} onPaletteSourceChange={setRenderPalette} />
            <BackgroundPicker value={renderBg} onChange={setRenderBg} hasStyleRef={!!renderStyleRef} />
            <MakeSpriteButton
              key={item.id}
              item={item}
              style={renderStyle}
              background={renderBg}
              styleRef={renderStyleRef}
              stylePrompt={renderStylePrompt}
              renderMode={renderMode}
              strength={renderStrength}
              paletteSource={renderPalette}
              label="Render art"
              busyLabel="Rendering your art…"
              className="btn-primary-cozy flex w-full items-center justify-center gap-2 px-6 py-3 text-base disabled:opacity-60"
              onSpriteSaved={(id, sprite) => { onSpriteSaved(id, sprite); setMode("sprite"); }}
              onNeedsBilling={() => setBillingHint(true)}
            />
            {billingHint && <SpriteBillingNotice testid="info-sprite-billing" />}
          </div>
        )}

        {!isGuest && (hasSprite || item.original_image) && (
          <div className="mt-3 flex flex-wrap items-center gap-3" data-testid="info-save-row">
            {hasSprite && (
              <button
                type="button"
                data-testid="info-save-sprite-btn"
                onClick={() => saveImage(mediaUrl(item.sprite_image), vehicleFilename(item, "sprite", "png"), "sprite")}
                className="flex items-center gap-1.5 rounded-full border-2 border-b-4 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
              >
                {savedKind === "sprite" ? <Check className="h-3.5 w-3.5 text-green-600" /> : <Download className="h-3.5 w-3.5" />}
                {savedKind === "sprite" ? "Saved ✓" : "Save artwork"}
              </button>
            )}
            {item.original_image && (
              <button
                type="button"
                data-testid="info-save-photo-btn"
                onClick={() => saveImage(mediaUrl(item.original_image), vehicleFilename(item, "photo", "jpg"), "photo")}
                className="flex items-center gap-1.5 rounded-full border-2 border-b-4 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
              >
                {savedKind === "photo" ? <Check className="h-3.5 w-3.5 text-green-600" /> : <Download className="h-3.5 w-3.5" />}
                {savedKind === "photo" ? "Saved ✓" : "Save photo"}
              </button>
            )}
            {hasSprite && (
              <WallpaperSaveButton
                spriteUrl={mediaUrl(item.sprite_image)}
                item={item}
                testid="info-save-wallpaper-btn"
                className="flex items-center gap-1.5 rounded-full border-2 border-b-4 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2 disabled:opacity-60"
              />
            )}
          </div>
        )}

        {((hasSprite && !isGuest) || (flags && (flags.rarest || flags.top_liked))) && (
          <div className="mt-3 flex items-center justify-between gap-2">
            {hasSprite && !isGuest ? (
              <ShareSpriteButton
                recordId={item.id}
                make={item.make}
                model={item.model}
                label="Share artwork"
                testid="info-share-btn"
                iconClassName="h-3.5 w-3.5"
                className="flex items-center gap-1.5 rounded-full border-2 border-b-4 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
              />
            ) : (
              <span />
            )}
            {flags && (flags.rarest || flags.top_liked) ? (
              <SpotlightPills rarest={flags.rarest} topLiked={flags.top_liked} rarestCount={flags.rarest_count} lovedRank={flags.loved_rank} vehicleId={item.id} testidPrefix="info" onNavigate={onClose} />
            ) : (
              <span />
            )}
          </div>
        )}

        {/* Make / model */}
        <h1
          data-testid="info-title"
          className="mt-6 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl"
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

        <ScannedTag item={item} className="mt-2" testid="info-scanned-tag" />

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

        {flags?.rarity && (
          <div className="mt-3" data-testid="info-rarity">
            <RarityBadge rarity={flags.rarity} showBlurb size="md" testid="info-rarity-badge" />
          </div>
        )}

        {/* Generation label — recognized (photo) values are authoritative */}
        {(genLabel || rangeLabel) && (
          <span
            data-testid="info-generation"
            className="mt-2 inline-block rounded-full border-2 border-border bg-card px-3 py-1 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground"
          >
            {[genLabel, rangeLabel].filter(Boolean).join(" · ")}
          </span>
        )}

        {/* Generations of this model collected */}
        {generationsCollected >= 2 && (
          <span
            data-testid="info-generations-collected"
            className="mt-2 ml-2 inline-flex items-center gap-1.5 rounded-full border-2 border-primary/50 bg-primary/10 px-3 py-1 font-vt323 text-[13px] uppercase tracking-wider text-primary"
          >
            <GitBranch className="h-3.5 w-3.5" />{`${generationsCollected} generations collected`}
          </span>
        )}

        {/* Owned toggle + View on map */}
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button
            data-testid="info-owned-toggle"
            onClick={toggleOwned}
            disabled={savingOwned || isGuest}
            title={isGuest ? "Available after signing up" : undefined}
            className={`flex items-center gap-2 rounded-full border-2 border-b-4 px-4 py-2 font-fredoka text-sm font-semibold transition-transform duration-150 active:translate-y-1 active:border-b-2 disabled:pointer-events-none disabled:opacity-50 ${
              item.owned
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-foreground hover:bg-muted"
            }`}
          >
            {savingOwned ? <Loader2 className="h-4 w-4 animate-spin" /> : <Key className="h-4 w-4" />}
            {item.owned ? "Owned" : "Mark as owned"}
          </button>
          {item.lat != null && item.lng != null && (
            <button
              data-testid="info-view-map"
              onClick={() => {
                onClose();
                navigate(`/map?lat=${item.lat}&lng=${item.lng}&id=${item.id}`);
              }}
              className="flex items-center gap-2 rounded-full border-2 border-b-4 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
            >
              <MapPin className="h-4 w-4 text-primary" /> View on map
            </button>
          )}
          {!isGuest && onDelete && (
            <button
              data-testid="info-delete-btn"
              onClick={async () => {
                const ok = await confirm({
                  title: "Remove this vehicle?",
                  description: `${item.make} ${item.model} will be removed from your garage. This can't be undone.`,
                  confirmText: "Remove",
                });
                if (ok) {
                  onDelete(item.id);
                  onClose();
                }
              }}
              title="Remove from garage"
              aria-label="Remove from garage"
              className="flex h-10 w-10 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          )}
        </div>

        {isGuest && (
          <SignUpNudge
            testid="vehicle-info-nudge"
            className="mt-4"
            message="Sign up to collect your own vehicles, mark them as owned, add notes & traits, and share your artworks."
          />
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
        {isGuest ? (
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

        {/* Mobile carousel controls are rendered as a viewport-fixed sibling below. */}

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
                    onClose();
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

        {/* My Notes (owner's personal notes, saved per scan) — kept at the bottom.
            Hidden for guests (read-only demo) unless a note already exists. */}
        {isGuest ? (
          noteText ? (
            <div className="mt-10">
              <div className="mb-4 flex items-center gap-2">
                <PenLine className="h-5 w-5 text-primary" />
                <h2 className="font-fredoka text-2xl font-bold text-foreground">Notes</h2>
              </div>
              <p className="rounded-xl border-2 border-border bg-card p-4 font-nunito text-sm leading-relaxed text-foreground">
                {noteText}
              </p>
            </div>
          ) : null
        ) : (
          <div className="mt-10">
            <div className="mb-4 flex items-center gap-2">
              <PenLine className="h-5 w-5 text-primary" />
              <h2 className="font-fredoka text-2xl font-bold text-foreground">My Notes</h2>
            </div>
            <div
              data-testid="info-notes-privacy"
              className="mb-3 inline-flex items-center gap-1.5 rounded-full border-2 border-border bg-muted px-2.5 py-0.5 font-fredoka text-[11px] font-semibold text-muted-foreground"
            >
              <Lock className="h-3 w-3" /> Only you can see this
            </div>
            <textarea
              data-testid="info-notes-input"
              value={noteText}
              onChange={(e) => setNoteText(e.target.value)}
              maxLength={1000}
              rows={4}
              placeholder="Where you spotted it, a memory, mods, why it caught your eye…"
              className="w-full resize-y rounded-xl border-2 border-border bg-card p-4 font-nunito text-sm leading-relaxed text-foreground outline-none transition-colors focus:border-primary"
            />
            <div className="mt-3 flex items-center justify-between gap-3">
              <span className="font-nunito text-xs text-muted-foreground">
                {noteText.length}/1000
              </span>
              <button
                data-testid="info-notes-save"
                onClick={saveNote}
                disabled={!noteDirty || savingNote}
                className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5 disabled:opacity-50"
              >
                {savingNote && <Loader2 className="h-4 w-4 animate-spin" />} Save notes
              </button>
            </div>
          </div>
        )}

        <div className="h-6" />
      </div>
    </div>

    {/* Mobile carousel controls: viewport-pinned (sibling of the blurred overlay
        so position:fixed anchors to the viewport, not the scroll container). */}
    {n > 1 && (
      <div className="pointer-events-none fixed bottom-4 left-0 right-0 z-[2200] flex justify-between px-5 sm:hidden">
        <button
          data-testid="info-prev-btn-mobile"
          onClick={prev}
          title="Previous"
          className="pointer-events-auto flex h-12 w-12 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground shadow-lg transition-transform duration-150 hover:bg-muted active:scale-95"
        >
          <ChevronLeft className="h-6 w-6" />
        </button>
        <button
          data-testid="info-next-btn-mobile"
          onClick={next}
          title="Next"
          className="pointer-events-auto flex h-12 w-12 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground shadow-lg transition-transform duration-150 hover:bg-muted active:scale-95"
        >
          <ChevronRight className="h-6 w-6" />
        </button>
      </div>
    )}
    </>,
    document.body
  );
}
