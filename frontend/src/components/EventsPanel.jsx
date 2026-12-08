import { useState, useEffect, useCallback, useRef } from "react";
import { toast } from "sonner";
import { Loader2, CalendarPlus, LocateFixed, CalendarClock, History, User as UserIcon, Search, X, Radio } from "lucide-react";
import api from "@/lib/api";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import EventCard from "@/components/EventCard";
import EventForm from "@/components/EventForm";
import { EVENT_TYPES } from "@/lib/eventUtils";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { useEventDrawer } from "@/context/EventDrawerContext";

const SCOPES = [
  { id: "upcoming", label: "Upcoming", Icon: CalendarClock },
  { id: "past", label: "Past", Icon: History },
  { id: "mine", label: "Mine", Icon: UserIcon },
];

export default function EventsPanel({ autoHost = false }) {
  const { user } = useAuth();
  const { settings } = useSettings();
  const { openEvent } = useEventDrawer();
  const { promptSignup } = useSignupPrompt();
  const isGuest = user?.is_guest;

  const [scope, setScope] = useState("upcoming");
  const [type, setType] = useState("all");
  const [events, setEvents] = useState(null);
  const [me, setMe] = useState(null);
  const [near, setNear] = useState(false);
  const [locating, setLocating] = useState(false);
  const [busyId, setBusyId] = useState(null);
  const [formOpen, setFormOpen] = useState(false);
  const [query, setQuery] = useState("");

  const acquireLocation = useCallback(() => {
    return new Promise((resolve) => {
      if (me) return resolve(me);
      if (!settings.locationEnabled) {
        toast.info("Turn on location features in Settings to sort by distance.");
        return resolve(null);
      }
      const fallbackHome = () => {
        const h = user?.home_location;
        if (h && h.lat != null && h.lng != null) {
          const m = { lat: h.lat, lng: h.lng };
          setMe(m);
          resolve(m);
        } else {
          toast.error("Location unavailable — allow location access, or set a home location on your profile.");
          resolve(null);
        }
      };
      if (!navigator.geolocation) return fallbackHome();
      setLocating(true);
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLocating(false);
          const m = { lat: pos.coords.latitude, lng: pos.coords.longitude };
          setMe(m);
          resolve(m);
        },
        () => { setLocating(false); fallbackHome(); },
        { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
      );
    });
  }, [me, settings.locationEnabled, user]);

  // Default to "Near me" on first mount when location is available.
  useEffect(() => {
    if (!settings.locationEnabled || isGuest) return;
    acquireLocation().then((m) => { if (m) setNear(true); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const load = useCallback(async () => {
    setEvents(null);
    try {
      const params = new URLSearchParams({ scope });
      if (type !== "all") params.set("type", type);
      if (near && me) { params.set("lat", me.lat); params.set("lng", me.lng); }
      const { data } = await api.get(`/events?${params.toString()}`);
      const list = data.events || [];
      if (near && me) {
        // Backend already sorts by distance when lat/lng provided; attach distance for display.
        setEvents(list);
      } else {
        setEvents(list);
      }
    } catch {
      setEvents([]);
    }
  }, [scope, type, near, me]);

  useEffect(() => { load(); }, [load]);

  const toggleNear = async () => {
    if (near) { setNear(false); return; }
    const m = await acquireLocation();
    if (m) setNear(true);
  };

  const toggleInterested = async (ev) => {
    if (isGuest) return toast.info("Sign up to save events you're interested in.");
    setBusyId(ev.id);
    try {
      const { data } = await api.post(`/events/${ev.id}/interested`);
      setEvents((prev) =>
        (prev || []).map((e) =>
          e.id === ev.id
            ? { ...e, is_interested: data.is_interested, interested_count: data.interested_count }
            : e
        )
      );
    } catch {
      toast.error("Couldn't update. Please try again.");
    } finally {
      setBusyId(null);
    }
  };

  const hostEvent = () => {
    if (isGuest) return promptSignup("Sign up for a free account to host an event.");
    setFormOpen(true);
  };

  // Auto-open the host form when arriving from a "Host an event" entry point.
  const autoHosted = useRef(false);
  useEffect(() => {
    if (autoHost && !autoHosted.current) {
      autoHosted.current = true;
      hostEvent();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoHost]);

  const distanceFor = (ev) => {
    if (!near || !me || !ev.location) return null;
    const R = 6371;
    const toRad = (d) => (d * Math.PI) / 180;
    const dLat = toRad(ev.location.lat - me.lat);
    const dLng = toRad(ev.location.lng - me.lng);
    const a = Math.sin(dLat / 2) ** 2 +
      Math.cos(toRad(me.lat)) * Math.cos(toRad(ev.location.lat)) * Math.sin(dLng / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(a));
  };

  const q = query.trim().toLowerCase();
  const filtered = (events || []).filter((ev) => {
    if (!q) return true;
    return [ev.title, ev.location?.name, ev.location?.address, ev.type, ev.description]
      .filter(Boolean)
      .some((s) => String(s).toLowerCase().includes(q));
  });

  const happening = scope === "upcoming" ? filtered.filter((e) => e.is_happening) : [];
  const happeningIds = new Set(happening.map((e) => e.id));
  const gridEvents = filtered.filter((e) => !happeningIds.has(e.id));

  return (
    <div data-testid="events-panel">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-fredoka text-xl font-bold text-foreground">Real-world meetups</h2>
        <button
          data-testid="events-host-btn"
          onClick={hostEvent}
          className="btn-primary-cozy flex items-center gap-2 px-4 py-2.5 text-sm"
        >
          <CalendarPlus className="h-4 w-4" /> Host an event
        </button>
      </div>

      <div
        data-testid="events-controls"
        className="sticky top-[var(--app-header-h)] z-30 -mx-4 mb-6 flex flex-wrap items-center gap-3 border-b-2 border-border/60 bg-background/95 px-4 py-3 backdrop-blur-md sm:-mx-8 sm:px-8"
      >
        <div className="inline-flex gap-1 rounded-2xl border-2 border-border bg-card p-1">
          {SCOPES.map((s) => {
            const active = scope === s.id;
            return (
              <button
                key={s.id}
                data-testid={`events-scope-${s.id}`}
                onClick={() => setScope(s.id)}
                className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 font-fredoka text-sm font-semibold transition-colors duration-150 ${
                  active ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"
                }`}
              >
                <s.Icon className="h-4 w-4" /> {s.label}
              </button>
            );
          })}
        </div>
        <button
          data-testid="events-near-me"
          onClick={toggleNear}
          disabled={locating}
          className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-nunito text-xs font-semibold transition-all duration-150 active:scale-95 disabled:opacity-60 ${
            near ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-foreground hover:bg-muted"
          }`}
        >
          {locating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <LocateFixed className="h-3.5 w-3.5" />}
          Near me
        </button>
        <div className="relative flex-1 min-w-[180px]">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            data-testid="events-search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search events…"
            className="w-full rounded-full border-2 border-border bg-card py-1.5 pl-9 pr-8 font-nunito text-sm text-foreground outline-none focus:border-primary"
          />
          {query && (
            <button
              data-testid="events-search-clear"
              onClick={() => setQuery("")}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      <div className="mb-6 flex flex-wrap gap-2">
        <button
          data-testid="events-type-all"
          onClick={() => setType("all")}
          className={`rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-colors ${
            type === "all" ? "border-primary bg-primary text-primary-foreground" : "border-border text-muted-foreground hover:bg-muted"
          }`}
        >All</button>
        {EVENT_TYPES.map((t) => (
          <button
            key={t}
            data-testid={`events-type-${t}`}
            onClick={() => setType(t)}
            className={`rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-colors ${
              type === t ? "border-primary bg-primary text-primary-foreground" : "border-border text-muted-foreground hover:bg-muted"
            }`}
          >{t}</button>
        ))}
      </div>

      {events === null ? (
        <SkeletonFeedGrid count={4} />
      ) : filtered.length === 0 ? (
        <div className="card-cozy p-16 text-center font-nunito text-sm text-muted-foreground">
          {query.trim()
            ? `No events match “${query.trim()}”.`
            : scope === "mine"
            ? "You haven't hosted any events yet — tap “Host an event” to add one."
            : scope === "past"
            ? "No past events to show."
            : "No upcoming events yet — be the first to host one!"}
        </div>
      ) : (
        <>
          {happening.length > 0 && (
            <div data-testid="events-happening-now" className="mb-8 rounded-2xl border-2 border-primary/40 bg-primary/5 p-4 sm:p-5">
              <div className="mb-4 flex items-center gap-2">
                <span className="relative flex h-2.5 w-2.5">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-primary opacity-75" />
                  <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-primary" />
                </span>
                <Radio className="h-4 w-4 text-primary" />
                <h3 className="font-fredoka text-base font-bold text-foreground">Happening now</h3>
                <span className="rounded-full bg-primary/15 px-2 py-0.5 font-vt323 text-[11px] uppercase tracking-widest text-primary">{happening.length} live</span>
              </div>
              <div data-testid="events-happening-grid" className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children">
                {happening.map((ev) => (
                  <EventCard
                    key={ev.id}
                    event={ev}
                    distanceKm={distanceFor(ev)}
                    busy={busyId === ev.id}
                    onOpen={(e) => openEvent(e.id, { from: "/feed?view=events", onChanged: load })}
                    onToggleInterested={toggleInterested}
                  />
                ))}
              </div>
            </div>
          )}
          {gridEvents.length > 0 && (
            <div data-testid="events-grid" className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children">
              {gridEvents.map((ev) => (
                <EventCard
                  key={ev.id}
                  event={ev}
                  distanceKm={distanceFor(ev)}
                  busy={busyId === ev.id}
                  onOpen={(e) => openEvent(e.id, { from: "/feed?view=events", onChanged: load })}
                  onToggleInterested={toggleInterested}
                />
              ))}
            </div>
          )}
        </>
      )}

      <EventForm open={formOpen} onOpenChange={setFormOpen} onSaved={() => { setScope("mine"); load(); }} />
    </div>
  );
}
