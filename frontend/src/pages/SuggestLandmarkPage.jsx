import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Landmark, Loader2, LocateFixed, MapPin, Search, Camera, X, AlertTriangle } from "lucide-react";
import api, { formatApiError, moderationReject } from "@/lib/api";
import { placeLabelFromAddress } from "@/lib/mapUtils";
import PageHeader from "@/components/PageHeader";
import EmptyState from "@/components/EmptyState";
import EventLocationPicker from "@/components/EventLocationPicker";
import { FieldError } from "@/components/FieldError";
import { SkeletonCard } from "@/components/Skeleton";
import { useAuth } from "@/context/AuthContext";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";
import { LANDMARK_CATEGORIES } from "@/lib/landmarks";

const inputCls = "w-full min-w-0 rounded-xl border-2 border-border bg-background px-3 py-2.5 font-nunito text-body text-foreground outline-none focus:border-primary";
const labelCls = "font-data text-body text-muted-foreground";
const REASON_MIN = 20;
const REASON_MAX = 280;

function PlaceSearch({ onPick }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const [busy, setBusy] = useState(false);
  const t = useRef(null);
  const run = (v) => {
    setQ(v);
    clearTimeout(t.current);
    if (v.trim().length < 3) return setResults([]);
    t.current = setTimeout(async () => {
      setBusy(true);
      try {
        const { data } = await api.get("/geo/search", { params: { q: v } });
        setResults(Array.isArray(data) ? data.slice(0, 6) : []);
      } catch {
        setResults([]);
      } finally {
        setBusy(false);
      }
    }, 400);
  };
  return (
    <div className="relative">
      <div className="flex items-center gap-2 rounded-xl border-2 border-border bg-background px-3">
        <Search className="icon-md text-muted-foreground" />
        <input data-testid="suggest-place-search" className="w-full bg-transparent py-2.5 font-nunito text-body outline-none"
          value={q} onChange={(e) => run(e.target.value)} placeholder="Search a place…" />
        {busy && <Loader2 className="icon-md animate-spin text-muted-foreground" />}
      </div>
      {results.length > 0 && (
        <div data-testid="suggest-place-results" className="absolute z-50 mt-1 w-full overflow-hidden rounded-xl border-2 border-border bg-card shadow-lg">
          {results.map((r, i) => (
            <button key={r.place_id || i} type="button" data-testid={`suggest-place-result-${i}`}
              onClick={() => { setResults([]); setQ(placeLabelFromAddress(r.address) || r.display_name); onPick(Number(r.lat), Number(r.lon)); }}
              className="flex w-full items-start gap-2 border-b border-border/60 px-3 py-2 text-left font-nunito text-body last:border-0 hover:bg-muted">
              <MapPin className="mt-0.5 icon-sm shrink-0 text-primary" />
              <span className="min-w-0">
                <span className="block font-semibold text-foreground">{placeLabelFromAddress(r.address) || r.display_name}</span>
                <span className="block truncate text-detail text-muted-foreground">{r.display_name}</span>
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function Duplicates({ items, ack, setAck }) {
  const { openLandmark } = useLandmarkDrawer();
  if (!items.length) return null;
  return (
    <div data-testid="suggest-duplicates" className="rounded-xl border-2 border-warning/50 bg-warning/10 p-4">
      <p className="flex items-center gap-2 font-fredoka text-body font-semibold text-foreground">
        <AlertTriangle className="icon-md text-warning" /> Is it one of these?
      </p>
      <ul className="mt-2 flex flex-col gap-1.5">
        {items.map((d, i) => (
          <li key={d.id || i} className="flex flex-wrap items-center justify-between gap-2 font-nunito text-detail">
            {d.kind === "landmark" ? (
              <button type="button" data-testid={`suggest-duplicate-${d.id}`} onClick={() => openLandmark(d.id)}
                className="min-w-0 truncate text-left font-semibold text-primary underline-offset-2 hover:underline">{d.name}</button>
            ) : (
              <span data-testid={`suggest-duplicate-pending-${i}`} className="min-w-0 truncate text-foreground">{d.name}</span>
            )}
            <span className="font-data text-muted-foreground">{d.distance_m < 1000 ? `${d.distance_m} m` : `${(d.distance_m / 1000).toFixed(1)} km`} away</span>
          </li>
        ))}
      </ul>
      <label className="mt-3 flex items-center gap-2 font-nunito text-body text-foreground">
        <input type="checkbox" data-testid="suggest-different-place" checked={ack} onChange={(e) => setAck(e.target.checked)} className="h-4 w-4 accent-[hsl(var(--primary))]" />
        It's a different place
      </label>
    </div>
  );
}

function SuggestForm({ eligibility }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [reason, setReason] = useState("");
  const [loc, setLoc] = useState(null);
  const [flyToken, setFlyToken] = useState(0);
  const [photo, setPhoto] = useState(null);
  const [dups, setDups] = useState([]);
  const [ack, setAck] = useState(false);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [locating, setLocating] = useState(false);
  const fileRef = useRef(null);

  const setPoint = (lat, lng, fly = true) => {
    setLoc({ lat, lng });
    setErrors((e) => ({ ...e, location: null }));
    if (fly) setFlyToken((n) => n + 1);
  };
  useEffect(() => {
    if (!loc) return;
    const t = setTimeout(() => {
      api.get("/landmark-suggestions/duplicates", { params: { lat: loc.lat, lng: loc.lng, name } })
        .then(({ data }) => { setDups(data.items || []); setAck(false); }).catch(() => setDups([]));
    }, 500);
    return () => clearTimeout(t);
  }, [loc, name]);

  const myLocation = () => {
    if (!navigator.geolocation) return toast.error("Your browser can't share your location.");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (p) => { setLocating(false); setPoint(p.coords.latitude, p.coords.longitude); },
      () => { setLocating(false); toast.error("Couldn't get your location. Allow location access and try again."); },
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const validate = () => {
    const e = {};
    if (name.trim().length < 2) e.name = "Add the landmark's name.";
    if (!category) e.category = "Choose a category.";
    if (!loc) e.location = "Set the location: drop a pin, search a place or use your location.";
    const n = reason.trim().length;
    if (n < REASON_MIN || n > REASON_MAX) e.reason = `Tell us why it's special in ${REASON_MIN}–${REASON_MAX} characters.`;
    if (dups.length && !ack) e.duplicates = "Check the possible matches above, or tick “It's a different place”.";
    setErrors(e);
    return !Object.keys(e).length;
  };

  const submit = async () => {
    if (!validate()) return toast.error("Please fix the highlighted fields.");
    setSaving(true);
    const form = new FormData();
    form.append("name", name.trim());
    form.append("category", category);
    form.append("reason", reason.trim());
    form.append("lat", String(loc.lat));
    form.append("lng", String(loc.lng));
    if (photo) form.append("image", photo);
    try {
      await api.post("/landmark-suggestions", form);
      toast.success("Thanks — an admin will review it");
      navigate("/garage?tab=landmarks");
    } catch (err) {
      const m = moderationReject(err);
      if (m) setErrors({ [m.field]: m.message });
      else toast.error(formatApiError(err.response?.data?.detail ?? "Couldn't send your suggestion."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div data-testid="suggest-form" className="flex flex-col gap-5">
      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Name</span>
        <input data-testid="suggest-name" className={inputCls} value={name} maxLength={120} placeholder="Ace Cafe London"
          onChange={(e) => { setName(e.target.value); setErrors((x) => ({ ...x, name: null })); }} />
        <FieldError testid="suggest-name-error" message={errors.name} />
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Category</span>
        <div className="flex flex-wrap gap-2">
          {LANDMARK_CATEGORIES.map((c) => (
            <button key={c.id} type="button" data-testid={`suggest-category-${c.id}`} aria-pressed={category === c.id}
              onClick={() => { setCategory(c.id); setErrors((x) => ({ ...x, category: null })); }}
              className={`pill-cozy${category === c.id ? " is-on" : ""}`}>
              <c.Icon className="icon-sm" /> {c.label}
            </button>
          ))}
        </div>
        <FieldError testid="suggest-category-error" message={errors.category} />
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Location</span>
        <PlaceSearch onPick={(lat, lng) => setPoint(lat, lng)} />
        <button type="button" data-testid="suggest-my-location" onClick={myLocation} disabled={locating} className="btn-ghost-cozy btn-sm w-fit disabled:opacity-60">
          {locating ? <Loader2 className="icon-sm animate-spin" /> : <LocateFixed className="icon-sm" />} Use my location
        </button>
        <EventLocationPicker lat={loc?.lat} lng={loc?.lng} flyToken={flyToken} precision="exact"
          defaultCenter={user?.home_location?.lat != null ? [user.home_location.lat, user.home_location.lng] : null}
          onPick={(lat, lng) => setPoint(lat, lng, false)} />
        <p className="font-nunito text-detail text-muted-foreground">Tap the map to drop or move the pin.</p>
        <FieldError testid="suggest-location-error" message={errors.location} />
      </div>

      <Duplicates items={dups} ack={ack} setAck={(v) => { setAck(v); setErrors((x) => ({ ...x, duplicates: null })); }} />
      <FieldError testid="suggest-duplicates-error" message={errors.duplicates} />

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Why is this special?</span>
        <textarea data-testid="suggest-reason" className={`${inputCls} min-h-[96px] resize-y`} value={reason} maxLength={REASON_MAX}
          placeholder="The legendary rockers' cafe on the North Circular, open since 1938."
          onChange={(e) => { setReason(e.target.value); setErrors((x) => ({ ...x, reason: null })); }} />
        <span data-testid="suggest-reason-count" className="self-end font-data text-fine text-muted-foreground">{reason.trim().length}/{REASON_MAX}</span>
        <FieldError testid="suggest-reason-error" message={errors.reason} />
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Photo (optional)</span>
        <input ref={fileRef} type="file" accept="image/*" className="hidden" data-testid="suggest-photo-input" onChange={(e) => setPhoto(e.target.files?.[0] || null)} />
        {photo ? (
          <div className="flex items-center gap-3">
            <img src={URL.createObjectURL(photo)} alt="" className="h-20 w-20 rounded-xl border-2 border-border object-cover" />
            <button type="button" data-testid="suggest-photo-remove" onClick={() => { setPhoto(null); if (fileRef.current) fileRef.current.value = ""; }} className="btn-ghost-cozy btn-sm">
              <X className="icon-sm" /> Remove
            </button>
          </div>
        ) : (
          <button type="button" data-testid="suggest-photo-add" onClick={() => fileRef.current?.click()} className="btn-ghost-cozy btn-sm w-fit">
            <Camera className="icon-sm" /> Add a photo
          </button>
        )}
        <FieldError testid="suggest-photo-error" message={errors.photo} />
      </div>

      <p className="font-nunito text-detail text-muted-foreground">
        An admin checks every suggestion. Only you and the admins can see it until it's approved. You have {eligibility.pending} of {eligibility.max_pending} waiting.
      </p>
      <button type="button" data-testid="suggest-submit" onClick={submit} disabled={saving} className="btn-primary-cozy btn-lg disabled:opacity-60">
        {saving ? <Loader2 className="icon-md animate-spin" /> : <Landmark className="icon-md" />} Send suggestion
      </button>
    </div>
  );
}

export default function SuggestLandmarkPage() {
  const navigate = useNavigate();
  const [elig, setElig] = useState(null);
  useEffect(() => {
    api.get("/landmark-suggestions/eligibility").then(({ data }) => setElig(data)).catch(() => setElig(false));
  }, []);
  return (
    <div data-testid="suggest-landmark-page">
      <PageHeader icon={Landmark} title="Suggest a Landmark" testid="suggest-landmark-header"
        subtitle="Know a great place that's missing? Tell us about it and an admin will review it." />
      <div className="mx-auto max-w-lg">
        {elig === null ? <SkeletonCard className="min-h-80" /> : !elig || !elig.eligible ? (
          <EmptyState testid="suggest-locked" variant="locked" title={`Unlocks at level ${elig?.min_level || 5}`}
            description={`Suggesting landmarks unlocks at level ${elig?.min_level || 5}. You're level ${elig?.level || 1}. Capture vehicles, add routes and join events to level up.`}>
            <button type="button" data-testid="suggest-locked-back" onClick={() => navigate("/feed?tab=landmarks")} className="btn-ghost-cozy btn-md">
              <Landmark className="icon-md" /> Browse landmarks
            </button>
          </EmptyState>
        ) : (
          <SuggestForm eligibility={elig} />
        )}
      </div>
    </div>
  );
}
