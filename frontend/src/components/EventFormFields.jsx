import { useState, useRef } from "react";
import { toast } from "sonner";
import { Loader2, MapPin, X, Search, MapPinned, Crosshair, LocateFixed } from "lucide-react";
import api, { formatApiError, moderationReject } from "@/lib/api";
import { placeLabelFromAddress } from "@/lib/mapUtils";
import VisibilityPicker from "@/components/VisibilityPicker";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import EventLocationPicker from "@/components/EventLocationPicker";
import PrecisionToggle from "@/components/PrecisionToggle";
import { FieldError } from "@/components/FieldError";
import EventCoverInput from "@/components/EventCoverInput";
import { EVENT_TYPES, RECURRENCE_OPTIONS, isoToLocalInput } from "@/lib/eventUtils";

const inputCls =
  "w-full min-w-0 rounded-xl border-2 border-border bg-background px-3 py-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary";
const labelCls = "font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground";

// The event create/edit form fields + submit. Rendered inside the EventForm
// modal (editing) and on the full-page EventCreatePage (hosting). Initializes
// once from `event`; callers remount (key) to reset.
const NO_ADDRESS_MSG = "Couldn't find an address for this spot. Move the pin, tap Use my location again, or search for the place.";

export default function EventFormFields({ event, onSaved }) {
  const { user } = useAuth();
  const { settings } = useSettings();
  const editing = !!event;
  const [title, setTitle] = useState(event?.title || "");
  const [type, setType] = useState(event?.type || "Meet");
  const [loc, setLoc] = useState(event?.location || null);
  const [address, setAddress] = useState(event?.location?.address || "");
  const [locQuery, setLocQuery] = useState(event?.location?.name || "");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [precision, setPrecision] = useState(event?.location?.precision || settings.defaultPrecision || "exact");
  const [showMap, setShowMap] = useState(!!event?.location);
  const [viewbox, setViewbox] = useState(null);
  const [flyToken, setFlyToken] = useState(0);
  const [startAt, setStartAt] = useState(isoToLocalInput(event?.start_at));
  const [endAt, setEndAt] = useState(isoToLocalInput(event?.end_at));
  const [recurrence, setRecurrence] = useState(event?.recurrence || "none");
  const [visibility, setVisibility] = useState(event?.visibility || "public");
  const [until, setUntil] = useState(event?.recurrence_until ? isoToLocalInput(event.recurrence_until).slice(0, 10) : "");
  const [url, setUrl] = useState(event?.url || "");
  const [description, setDescription] = useState(event?.description || "");
  const [cover, setCover] = useState(event?.cover_image || null);
  const [coverBusy, setCoverBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const clearErr = (f) => setFieldErrors((p) => (p[f] ? { ...p, [f]: undefined } : p));
  const debounce = useRef(null);

  const runSearch = (q) => {
    setLocQuery(q);
    clearErr("location");
    clearTimeout(debounce.current);
    if (q.trim().length < 3) { setResults([]); return; }
    debounce.current = setTimeout(async () => {
      setSearching(true);
      try {
        const vb = viewbox ? `&viewbox=${encodeURIComponent(viewbox)}&bounded=0` : "";
        const { data } = await api.get(`/geo/search?q=${encodeURIComponent(q)}${vb}`);
        setResults(Array.isArray(data) ? data.slice(0, 6) : []);
      } catch {
        setResults([]);
      } finally {
        setSearching(false);
      }
    }, 350);
  };

  const pick = (r) => {
    reverseReq.current += 1; // a search pick wins over any lookup still in flight
    cancelGeo();
    setResolving(false);
    // Never fall back to the full address as the public name (Approx would leak it).
    const name = placeLabelFromAddress(r.address) || r.name || locQuery;
    setLoc({ name, lat: parseFloat(r.lat), lng: parseFloat(r.lon) });
    setLocQuery(name);
    setAddress(r.display_name || "");
    setResults([]);
    setShowMap(true);
    setFlyToken((t) => t + 1);
  };

  // Only the newest lookup may fill the address, and the old one is cleared first,
  // so a moved pin or "Use my location" never keeps a previous place's address.
  const reverseReq = useRef(0);
  const geoReq = useRef(0);
  const [locating, setLocating] = useState(false);
  // Cancel a pending "Use my location" when the host picks a place another way.
  const cancelGeo = () => {
    geoReq.current += 1;
    setLocating(false);
  };
  const [resolving, setResolving] = useState(false);
  const reverseFill = async (lat, lng) => {
    const req = ++reverseReq.current;
    setAddress("");
    setResolving(true);
    try {
      const { data } = await api.get(`/geo/reverse?lat=${lat}&lng=${lng}&zoom=18`);
      if (req !== reverseReq.current) return;
      const label = placeLabelFromAddress(data?.address);
      setLoc((l) => ({ name: label || l?.name || "Dropped pin", lat, lng }));
      if (data?.display_name) {
        clearErr("location");
        setAddress(data.display_name);
        setLocQuery(label || data.display_name);
      } else {
        if (precision === "exact") setFieldErrors((p) => ({ ...p, location: NO_ADDRESS_MSG }));
      }
    } catch {
      if (req !== reverseReq.current) return;
      setLoc((l) => ({ name: l?.name || "Dropped pin", lat, lng }));
      if (precision === "exact") setFieldErrors((p) => ({ ...p, location: NO_ADDRESS_MSG }));
    } finally {
      if (req === reverseReq.current) setResolving(false);
    }
  };

  const onPinMove = (lat, lng) => {
    cancelGeo();
    setLoc({ name: "Dropped pin", lat, lng }); // never keep the previous venue's name
    reverseFill(lat, lng);
  };

  const useMyLocation = () => {
    if (!navigator.geolocation) return toast.error("Location isn't supported on this device. Search or drop a pin instead.");
    const g = ++geoReq.current;
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        if (g !== geoReq.current) return; // a later pick, pin move or clear wins
        const { latitude: lat, longitude: lng } = pos.coords;
        setLocating(false);
        clearErr("location");
        setLoc({ name: "My location", lat, lng });
        setLocQuery("My location");
        setShowMap(true);
        setFlyToken((t) => t + 1);
        reverseFill(lat, lng);
      },
      () => {
        if (g !== geoReq.current) return;
        setLocating(false);
        toast.error("Couldn't get your location. Check location permission, or search / drop a pin instead.");
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const openMap = () => {
    setShowMap(true);
    setFlyToken((t) => t + 1);
  };

  const submit = async () => {
    if (title.trim().length < 2) return toast.error("Please add an event title.");
    if (!loc || loc.lat == null || loc.lng == null) return toast.error("Please set a location on the map.");
    if (precision === "exact" && !address.trim()) {
      setFieldErrors((p) => ({ ...p, location: NO_ADDRESS_MSG }));
      return toast.error(NO_ADDRESS_MSG);
    }
    if (!startAt) return toast.error("Please set a start date & time.");
    setSaving(true);
    setFieldErrors({});

    const location = {
      name: loc.name || locQuery || "Event location",
      lat: loc.lat,
      lng: loc.lng,
      address: address.trim() || null,
      precision,
    };

    const payload = {
      title: title.trim(),
      type,
      location,
      start_at: new Date(startAt).toISOString(),
      end_at: endAt ? new Date(endAt).toISOString() : null,
      recurrence,
      recurrence_until: recurrence !== "none" && until ? new Date(until).toISOString() : null,
      url: url.trim() || null,
      description: description.trim() || null,
      visibility,
      cover_image: cover,
    };
    try {
      const { data } = editing
        ? await api.put(`/events/${event.id}`, payload)
        : await api.post("/events", payload);
      toast.success(editing ? "Event updated!" : "Event published!");
      onSaved?.(data);
    } catch (err) {
      const m = moderationReject(err);
      if (m) setFieldErrors({ [m.field]: m.message });
      else toast.error(formatApiError(err.response?.data?.detail ?? "Couldn't save the event."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Cover photo (optional)</span>
        <EventCoverInput value={cover} onBusy={setCoverBusy} onChange={(v) => { setCover(v); clearErr("cover_image"); }} />
        <FieldError testid="event-cover-error" message={fieldErrors.cover_image} />
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Title</span>
        <input data-testid="event-title-input" className={inputCls} value={title} maxLength={100}
          onChange={(e) => { setTitle(e.target.value); clearErr("title"); }} placeholder="Saturday Cars & Coffee" />
        <FieldError testid="event-title-error" message={fieldErrors.title} appeal={{ field: "title", text: title, context: "Event title" }} />
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Type</span>
        <div className="flex flex-wrap gap-2">
          {EVENT_TYPES.map((t) => (
            <button key={t} type="button" data-testid={`event-type-${t}`} onClick={() => setType(t)}
              className={`rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-colors ${
                type === t ? "border-primary bg-primary text-primary-foreground" : "border-border text-muted-foreground hover:bg-muted"
              }`}>{t}</button>
          ))}
        </div>
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Location</span>
        <div className="relative">
          <div className="flex items-center gap-2 rounded-xl border-2 border-border bg-background px-3">
            <Search className="h-4 w-4 text-muted-foreground" />
            <input data-testid="event-location-search" className="w-full bg-transparent py-2.5 font-nunito text-sm outline-none"
              value={locQuery} onChange={(e) => runSearch(e.target.value)} placeholder="Search a place or address…" />
            {searching && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
          </div>
          {results.length > 0 && (
            <div data-testid="event-location-results" className="absolute z-50 mt-1 w-full overflow-hidden rounded-xl border-2 border-border bg-card shadow-lg">
              {results.map((r, i) => (
                <button key={i} type="button" data-testid={`event-location-result-${i}`} onClick={() => pick(r)}
                  className="flex w-full items-start gap-2 border-b border-border/60 px-3 py-2 text-left font-nunito text-sm last:border-0 hover:bg-muted">
                  <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />
                  <span className="min-w-0">
                    <span className="block font-semibold text-foreground">{placeLabelFromAddress(r.address) || r.display_name}</span>
                    <span className="block truncate text-xs text-muted-foreground">{r.display_name}</span>
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
        <FieldError testid="event-location-error" message={fieldErrors.location} appeal={{ field: "location", text: loc?.name || locQuery, context: "Event location" }} />

        <div className="flex flex-wrap gap-2">
          <button type="button" data-testid="event-use-my-location" onClick={useMyLocation} disabled={locating}
            className="btn-ghost-cozy flex w-fit items-center gap-1.5 px-3 py-1.5 text-xs disabled:opacity-60">
            {locating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <LocateFixed className="h-3.5 w-3.5" />} Use my location
          </button>
          {!showMap && !loc && (
            <button type="button" data-testid="event-open-map" onClick={openMap}
              className="btn-ghost-cozy flex w-fit items-center gap-1.5 px-3 py-1.5 text-xs">
              <MapPinned className="h-3.5 w-3.5" /> Or drop a pin on the map
            </button>
          )}
        </div>

        {(showMap || loc) && (
          <div className="mt-1 flex flex-col gap-1.5">
            <EventLocationPicker
              lat={loc?.lat}
              lng={loc?.lng}
              defaultCenter={user?.home_location?.lat != null ? [user.home_location.lat, user.home_location.lng] : null}
              flyToken={flyToken}
              onPick={onPinMove}
              onViewport={setViewbox}
              precision={precision}
            />
            <span className="flex items-center gap-1.5 font-nunito text-xs text-muted-foreground">
              <Crosshair className="h-3 w-3 text-primary" />
              {loc ? "Search above, or tap the map / drag the pin to fine-tune the exact spot." : "Tap the map to drop your event pin."}
            </span>
          </div>
        )}

        {loc && (
          <div className="flex flex-col gap-0.5">
            <span className="flex items-center gap-1.5 font-nunito text-xs text-foreground/80">
              <MapPin className="h-3 w-3 text-primary" /> <b>{loc.name}</b>
              <button type="button" data-testid="event-location-clear" onClick={() => { cancelGeo(); reverseReq.current += 1; setResolving(false); setLoc(null); setLocQuery(""); setAddress(""); }} className="text-muted-foreground hover:text-destructive"><X className="h-3 w-3" /></button>
            </span>
            {precision === "exact" && address && (
              <span data-testid="event-location-address" className="pl-4 font-nunito text-xs text-muted-foreground">{address}</span>
            )}
            {precision === "obscured" && (
              <span data-testid="event-location-approx-hint" className="pl-4 font-nunito text-xs text-muted-foreground">Guests will only see the nearby area, not this place name.</span>
            )}
          </div>
        )}

        {loc && (
          <div className="mt-1">
            <PrecisionToggle
              precision={precision}
              setPrecision={setPrecision}
              exactTestId="event-precision-exact"
              fuzzyTestId="event-precision-obscured"
            />
          </div>
        )}
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Who can see this event</span>
        <VisibilityPicker
          value={visibility}
          onChange={setVisibility}
          options={["private", "public"]}
          hints={{
            public: "Shown on the map and in the events list for everyone.",
            private: "Only people you send the link to can see it, RSVP or check in.",
          }}
          testid="event-visibility"
        />
      </div>

      <div className="flex flex-col gap-3">
        <div className="flex flex-col gap-1.5">
          <span className={labelCls}>Starts</span>
          <input data-testid="event-start-input" type="datetime-local" className={inputCls} style={{ maxWidth: "220px" }} value={startAt} onChange={(e) => setStartAt(e.target.value)} />
        </div>
        <div className="flex flex-col gap-1.5">
          <span className={labelCls}>Ends (optional)</span>
          <input data-testid="event-end-input" type="datetime-local" className={inputCls} style={{ maxWidth: "220px" }} value={endAt} onChange={(e) => setEndAt(e.target.value)} />
        </div>
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Repeats</span>
        <select data-testid="event-recurrence-select" className={inputCls} style={{ maxWidth: "220px" }} value={recurrence} onChange={(e) => setRecurrence(e.target.value)}>
          {RECURRENCE_OPTIONS.map((o) => (
            <option key={o.id} value={o.id}>{o.label}</option>
          ))}
        </select>
        {recurrence !== "none" && (
          <div className="mt-1 flex flex-col gap-1.5">
            <span className={labelCls}>Repeats until (optional)</span>
            <input data-testid="event-until-input" type="date" className={inputCls} style={{ maxWidth: "220px" }} value={until} onChange={(e) => setUntil(e.target.value)} />
          </div>
        )}
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Link (optional)</span>
        <input data-testid="event-url-input" className={inputCls} value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://…" />
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Details (optional)</span>
        <textarea data-testid="event-description-input" className={`${inputCls} min-h-[80px] resize-y`} value={description} maxLength={1500}
          onChange={(e) => { setDescription(e.target.value); clearErr("description"); }} placeholder="What should drivers know?" />
        <FieldError testid="event-description-error" message={fieldErrors.description} appeal={{ field: "description", text: description, context: "Event details" }} />
      </div>

      <button data-testid="event-submit" onClick={submit} disabled={saving || locating || resolving || coverBusy}
        className="btn-primary-cozy flex items-center justify-center gap-2 py-3 disabled:opacity-60">
        {(saving || locating || resolving) && <Loader2 className="h-4 w-4 animate-spin" />}
        {locating || resolving ? "Finding the address…" : editing ? "Save changes" : "Publish event"}
      </button>
    </div>
  );
}
