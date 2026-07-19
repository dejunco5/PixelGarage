import { useState, useEffect, useRef } from "react";
import { toast } from "sonner";
import { Loader2, MapPin, X, Search, MapPinned, Crosshair } from "lucide-react";
import api from "@/lib/api";
import { placeLabelFromAddress } from "@/lib/mapUtils";
import { useAuth } from "@/context/AuthContext";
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
  const editing = !!event;
  const [title, setTitle] = useState("");
  const [type, setType] = useState("Meet");
  const [loc, setLoc] = useState(null);
  const [address, setAddress] = useState("");
  const [locQuery, setLocQuery] = useState("");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [locating, setLocating] = useState(false);
  const [addrResults, setAddrResults] = useState([]);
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
    setAddrResults([]);
    setViewbox(null);
    setShowMap(!!event?.location);
    setFlyToken((t) => t + 1);
    setStartAt(isoToLocalInput(event?.start_at));
    setEndAt(isoToLocalInput(event?.end_at));
    setRecurrence(event?.recurrence || "none");
    setUntil(event?.recurrence_until ? isoToLocalInput(event.recurrence_until).slice(0, 10) : "");
    setUrl(event?.url || "");
    setDescription(event?.description || "");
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
    setResults([]);
    setShowMap(true);
    setFlyToken((t) => t + 1);
    // Prefill the exact-address field with the full display name if empty.
    if (!address && r.display_name) setAddress(r.display_name);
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
        if (!locQuery) setLocQuery(label || data.display_name);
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

  // Geocode the typed exact address. One hit → pin it; several → show a chooser
  // menu (with each match's city/state/country) so the user zeroes in.
  const findAddress = async () => {
    const q = address.trim();
    if (q.length < 3) return toast.error("Type an address first, then tap Find.");
    setLocating(true);
    setAddrResults([]);
    try {
      const vb = viewbox ? `&viewbox=${encodeURIComponent(viewbox)}&bounded=0` : "";
      const { data } = await api.get(`/geo/search?q=${encodeURIComponent(q)}${vb}`);
      const hits = Array.isArray(data) ? data : [];
      if (hits.length === 0) {
        toast.error("Couldn't find that address. Add a city or ZIP, or drop the pin on the map.");
      } else if (hits.length === 1) {
        pickAddress(hits[0]);
        toast.success("Pinned that address on the map.");
      } else {
        setAddrResults(hits.slice(0, 6));
        toast.info("Multiple matches — pick the right one below.");
      }
    } catch {
      toast.error("Address lookup failed. Drop the pin on the map instead.");
    } finally {
      setLocating(false);
    }
  };

  // Select one geocoder match: place the pin and adopt its full display address.
  const pickAddress = (h) => {
    const label = placeLabelFromAddress(h.address) || loc?.name || "Event location";
    setLoc({ name: label, lat: parseFloat(h.lat), lng: parseFloat(h.lon) });
    setAddress(h.display_name || address);
    setAddrResults([]);
    setShowMap(true);
    setFlyToken((t) => t + 1);
  };

  const submit = async () => {
    if (title.trim().length < 2) return toast.error("Please add an event title.");
    if (!loc || loc.lat == null || loc.lng == null) return toast.error("Please set a location on the map.");
    if (!startAt) return toast.error("Please set a start date & time.");
    setSaving(true);

    // WYSIWYG: save exactly the pin the user sees — no silent re-geocoding.
    const location = {
      name: loc.name || locQuery || "Event location",
      lat: loc.lat,
      lng: loc.lng,
      address: address.trim() || null,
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
      toast.error(err.response?.data?.detail || "Couldn't save the event.");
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
            <div className="absolute z-50 mt-1 w-full overflow-hidden rounded-xl border-2 border-border bg-card shadow-lg">
              {results.map((r, i) => (
                <button key={i} type="button" data-testid={`event-location-result-${i}`} onClick={() => pick(r)}
                  className="flex w-full items-start gap-2 px-3 py-2 text-left font-nunito text-sm hover:bg-muted">
                  <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />
                  <span className="truncate">{r.display_name}</span>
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
            />
            <span className="flex items-center gap-1.5 font-nunito text-xs text-muted-foreground">
              <Crosshair className="h-3 w-3 text-primary" />
              {loc ? "Tap the map or drag the pin to fine-tune the exact spot." : "Tap the map to drop your event pin."}
            </span>
          </div>
        )}

        {loc && (
          <span className="flex items-center gap-1.5 font-nunito text-xs text-foreground/70">
            <MapPin className="h-3 w-3 text-primary" /> {loc.name}
            <button type="button" data-testid="event-location-clear" onClick={() => { setLoc(null); setLocQuery(""); setAddress(""); }} className="text-muted-foreground hover:text-destructive"><X className="h-3 w-3" /></button>
          </span>
        )}
      </div>

      <div className="flex flex-col gap-1.5">
        <span className={labelCls}>Exact address (optional)</span>
        <div className="flex items-stretch gap-2">
          <input data-testid="event-address-input" className={inputCls} value={address} maxLength={250}
            onChange={(e) => { setAddress(e.target.value); if (addrResults.length) setAddrResults([]); }}
            onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); findAddress(); } }}
            placeholder="123 Main St, Springfield…" />
          <button type="button" data-testid="event-address-find" onClick={findAddress} disabled={locating}
            className="btn-ghost-cozy flex shrink-0 items-center gap-1.5 px-3 text-sm disabled:opacity-60">
            {locating ? <Loader2 className="h-4 w-4 animate-spin" /> : <MapPinned className="h-4 w-4" />} Find
          </button>
        </div>
        {addrResults.length > 0 && (
          <div data-testid="event-address-results" className="overflow-hidden rounded-xl border-2 border-border bg-card shadow-sm">
            <p className="border-b border-border bg-muted/40 px-3 py-1.5 font-vt323 text-xs uppercase tracking-widest text-muted-foreground">
              Pick the right match
            </p>
            {addrResults.map((r, i) => (
              <button key={i} type="button" data-testid={`event-address-result-${i}`} onClick={() => pickAddress(r)}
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
        <span className="font-nunito text-xs text-muted-foreground">Type an address and tap <b>Find</b> to place the pin, then drag it if needed.</span>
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
