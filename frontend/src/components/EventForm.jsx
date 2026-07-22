import { useState, useEffect, useRef } from "react";
import { toast } from "sonner";
import { Loader2, MapPin, X, Search, MapPinned, Crosshair, EyeOff } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { placeLabelFromAddress } from "@/lib/mapUtils";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import EventLocationPicker from "@/components/EventLocationPicker";
import { EVENT_TYPES, RECURRENCE_OPTIONS, isoToLocalInput } from "@/lib/eventUtils";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from "@/components/ui/drawer";

const inputCls =
  "w-full min-w-0 rounded-xl border-2 border-border bg-background px-3 py-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary";
const labelCls = "font-vt323 text-sm uppercase tracking-widest text-muted-foreground";
const MOBILE_QUERY = "(max-width: 767px)";

export default function EventForm({ open, onOpenChange, event, onSaved }) {
  const { user } = useAuth();
  const { settings } = useSettings();
  const editing = !!event;
  const [title, setTitle] = useState("");
  const [type, setType] = useState("Meet");
  const [loc, setLoc] = useState(null);
  const [address, setAddress] = useState("");
  const [locQuery, setLocQuery] = useState("");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [precision, setPrecision] = useState("exact");
  const [showMap, setShowMap] = useState(false);
  const [viewbox, setViewbox] = useState(null);
  const [flyToken, setFlyToken] = useState(0);
  const [startAt, setStartAt] = useState("");
  const [endAt, setEndAt] = useState("");
  const [recurrence, setRecurrence] = useState("none");
  const [until, setUntil] = useState("");
  const [url, setUrl] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [mobile, setMobile] = useState(
    typeof window !== "undefined" && window.matchMedia(MOBILE_QUERY).matches
  );
  const debounce = useRef(null);

  useEffect(() => {
    const mq = window.matchMedia(MOBILE_QUERY);
    const onChange = () => setMobile(mq.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    if (!open) return;
    setTitle(event?.title || "");
    setType(event?.type || "Meet");
    setLoc(event?.location || null);
    setAddress(event?.location?.address || "");
    setLocQuery(event?.location?.name || "");
    setResults([]);
    setPrecision(event?.location?.precision || settings.defaultPrecision || "exact");
    setViewbox(null);
    setShowMap(!!event?.location);
    setFlyToken((t) => t + 1);
    setStartAt(isoToLocalInput(event?.start_at));
    setEndAt(isoToLocalInput(event?.end_at));
    setRecurrence(event?.recurrence || "none");
    setUntil(event?.recurrence_until ? isoToLocalInput(event.recurrence_until).slice(0, 10) : "");
    setUrl(event?.url || "");
    setDescription(event?.description || "");
    // Reset the form only when the dialog opens or the target event changes;
    // settings.defaultPrecision is intentionally read as an initial value, not tracked.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, event]);

  const runSearch = (q) => {
    setLocQuery(q);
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
    const name = placeLabelFromAddress(r.address) || r.display_name || locQuery;
    setLoc({ name, lat: parseFloat(r.lat), lng: parseFloat(r.lon) });
    setLocQuery(name);
    setAddress(r.display_name || "");
    setResults([]);
    setShowMap(true);
    setFlyToken((t) => t + 1);
  };

  // Reverse-geocode a dragged/clicked pin to keep the address + place label in
  // sync with wherever the user drops it (street-level detail).
  const reverseFill = async (lat, lng) => {
    try {
      const { data } = await api.get(`/geo/reverse?lat=${lat}&lng=${lng}&zoom=18`);
      const label = placeLabelFromAddress(data?.address);
      setLoc((l) => ({ name: label || l?.name || "Dropped pin", lat, lng }));
      if (data?.display_name) {
        setAddress(data.display_name);
        setLocQuery(label || data.display_name);
      }
    } catch {
      setLoc((l) => ({ name: l?.name || "Dropped pin", lat, lng }));
    }
  };

  const onPinMove = (lat, lng) => {
    setLoc((l) => ({ name: l?.name || "Dropped pin", lat, lng }));
    reverseFill(lat, lng);
  };

  const openMap = () => {
    setShowMap(true);
    setFlyToken((t) => t + 1);
  };

  const submit = async () => {
    if (title.trim().length < 2) return toast.error("Please add an event title.");
    if (!loc || loc.lat == null || loc.lng == null) return toast.error("Please set a location on the map.");
    if (!startAt) return toast.error("Please set a start date & time.");
    setSaving(true);

    // WYSIWYG: save exactly the pin the user sees. The server fuzzes coords and
    // drops the street address when precision is "obscured".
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
    };
    try {
      const { data } = editing
        ? await api.put(`/events/${event.id}`, payload)
        : await api.post("/events", payload);
      toast.success(editing ? "Event updated!" : "Event published! 🎉");
      onSaved?.(data);
      onOpenChange(false);
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail ?? "Couldn't save the event."));
    } finally {
      setSaving(false);
    }
  };

  const body = (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Title</span>
        <input data-testid="event-title-input" className={inputCls} value={title} maxLength={100}
          onChange={(e) => setTitle(e.target.value)} placeholder="Saturday Cars & Coffee" />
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

        {!showMap && !loc && (
          <button type="button" data-testid="event-open-map" onClick={openMap}
            className="btn-ghost-cozy flex w-fit items-center gap-1.5 px-3 py-1.5 text-xs">
            <MapPinned className="h-3.5 w-3.5" /> Or drop a pin on the map
          </button>
        )}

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
              <button type="button" data-testid="event-location-clear" onClick={() => { setLoc(null); setLocQuery(""); setAddress(""); }} className="text-muted-foreground hover:text-destructive"><X className="h-3 w-3" /></button>
            </span>
            {precision === "exact" && address && (
              <span data-testid="event-location-address" className="pl-4 font-nunito text-xs text-muted-foreground">{address}</span>
            )}
          </div>
        )}

        {loc && (
          <div className="mt-1 flex flex-col gap-1.5">
            <span className="font-nunito text-xs text-muted-foreground">How precise should the public location be?</span>
            <div className="inline-flex w-fit gap-1 rounded-xl border-2 border-border bg-card p-1">
              <button type="button" data-testid="event-precision-exact" onClick={() => setPrecision("exact")}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                  precision === "exact" ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                }`}>
                <MapPin className="h-3.5 w-3.5" /> Exact
              </button>
              <button type="button" data-testid="event-precision-obscured" onClick={() => setPrecision("obscured")}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                  precision === "obscured" ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                }`}>
                <EyeOff className="h-3.5 w-3.5" /> Fuzzy
              </button>
            </div>
            <span className="font-nunito text-xs text-muted-foreground">
              {precision === "obscured"
                ? "Only an approximate area (~500 m) is shared — the exact address stays private."
                : "The exact pin and address are shown to everyone."}
            </span>
          </div>
        )}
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
          onChange={(e) => setDescription(e.target.value)} placeholder="What should drivers know?" />
      </div>

      <button data-testid="event-submit" onClick={submit} disabled={saving}
        className="btn-primary-cozy flex items-center justify-center gap-2 py-3 disabled:opacity-60">
        {saving && <Loader2 className="h-4 w-4 animate-spin" />}
        {editing ? "Save changes" : "Publish event"}
      </button>
    </div>
  );

  const heading = editing ? "Edit event" : "Host an event";

  if (mobile) {
    return (
      <Drawer open={open} onOpenChange={onOpenChange}>
        <DrawerContent data-testid="event-form" className="z-[130] max-h-[94vh] border-2 border-border">
          <DrawerHeader className="pb-2">
            <DrawerTitle className="font-fredoka text-left">{heading}</DrawerTitle>
          </DrawerHeader>
          <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-8">{body}</div>
        </DrawerContent>
      </Drawer>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg" data-testid="event-form">
        <DialogHeader>
          <DialogTitle className="font-fredoka">{heading}</DialogTitle>
          <DialogDescription className="sr-only">Fill in the event details, set a location on the map, and choose a date and time.</DialogDescription>
        </DialogHeader>
        {body}
      </DialogContent>
    </Dialog>
  );
}
