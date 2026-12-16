import { useState, useEffect, useCallback, useMemo } from "react";
import { SectionHeading } from "@/components/SectionHeading";
import { toast } from "sonner";
import { Radio } from "lucide-react";
import api from "@/lib/api";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import { CreateButton } from "@/components/CreateMenu";
import EventCard from "@/components/EventCard";
import { useAuth } from "@/context/AuthContext";
import { useEventDrawer } from "@/context/EventDrawerContext";

const matchesSearch = (ev, q) =>
  !q ||
  [ev.title, ev.location?.name, ev.location?.address, ev.type, ev.description]
    .filter(Boolean)
    .some((s) => String(s).toLowerCase().includes(q));

// Controlled events grid. The parent (FeedPage) owns scope / types / search / sort
// (rendered in the shared control bar) and passes them in; this only fetches +
// renders + handles "interested". Hosting a new event lives on EventCreatePage.
export default function EventsPanel({
  scope = "upcoming",
  types = [],
  onFacets,
  search = "",
  near = false,
  sort = "",
  me = null,
  reloadKey = 0,
  backTo = "/feed?view=events",
}) {
  const { user } = useAuth();
  const { openEvent } = useEventDrawer();
  const isGuest = user?.is_guest;

  const [events, setEvents] = useState(null);
  const [loadErr, setLoadErr] = useState(false);
  const [busyId, setBusyId] = useState(null);

  const load = useCallback(async () => {
    setEvents(null);
    setLoadErr(false);
    try {
      const params = new URLSearchParams({ scope });
      if (near && me) {
        params.set("lat", me.lat);
        params.set("lng", me.lng);
      }
      if (sort) params.set("sort", sort);
      const { data } = await api.get(`/events?${params.toString()}`);
      setEvents(data.events || []);
    } catch {
      setLoadErr(true);
      setEvents([]);
    }
  }, [scope, near, me, sort]);

  useEffect(() => { load(); }, [load, reloadKey]);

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

  const q = search.trim().toLowerCase();

  // Facet counts per event type (reflect scope + search, not the type selection),
  // surfaced to the parent's Filter & Sort menu.
  const typeCounts = useMemo(() => {
    const m = {};
    (events || []).forEach((ev) => {
      if (matchesSearch(ev, q) && ev.type) m[ev.type] = (m[ev.type] || 0) + 1;
    });
    return m;
  }, [events, q]);

  useEffect(() => { onFacets?.(typeCounts); }, [typeCounts, onFacets]);

  const filtered = useMemo(
    () =>
      (events || []).filter(
        (ev) => matchesSearch(ev, q) && (types.length === 0 || types.includes(ev.type))
      ),
    [events, q, types]
  );

  const happening = scope === "upcoming" ? filtered.filter((e) => e.is_happening) : [];
  const happeningIds = new Set(happening.map((e) => e.id));
  const gridEvents = filtered.filter((e) => !happeningIds.has(e.id));

  return (
    <div data-testid="events-panel">
      {events === null ? (
        <SkeletonFeedGrid count={6} />
      ) : loadErr ? (
        <EmptyState testid="events-load-error" title="Couldn't load events" description="Please check your connection and try again.">
          <button type="button" data-testid="events-retry" onClick={load} className="btn-ghost-cozy btn-md">Try again</button>
        </EmptyState>
      ) : filtered.length === 0 ? (
        <EmptyState
          testid="events-empty"
          variant={q ? "filtered" : "default"}
          title={
            q
              ? "No events match"
              : scope === "mine"
              ? "No events hosted yet"
              : scope === "past"
              ? "No past events"
              : "No upcoming events yet"
          }
          description={
            q
              ? `No events match “${search.trim()}”.`
              : scope === "mine"
              ? "Host your first meetup."
              : scope === "past"
              ? "No past events to show."
              : "Be the first to host a real-world meetup!"
          }
        >
          {!q && scope !== "past" && !user?.is_guest && <CreateButton id="event" testid="events-empty-create" />}
        </EmptyState>
      ) : (
        <>
          {happening.length > 0 && (
            <div data-testid="events-happening-now" className="mb-8 rounded-2xl border-2 border-border bg-muted p-4 sm:p-5">
              <div className="mb-4 flex items-center gap-2">
                <span className="relative flex h-2.5 w-2.5">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-muted opacity-75" />
                  <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-muted" />
                </span>
                <Radio className="icon-md text-muted-foreground" />
                <SectionHeading as="h3" kicker="happening-now">Happening now</SectionHeading>
                <span className="rounded-full bg-muted px-2 py-0.5 font-data text-fine text-foreground">{happening.length} live</span>
              </div>
              <div data-testid="events-happening-grid" className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children">
                {happening.map((ev) => (
                  <EventCard
                    key={ev.id}
                    event={ev}
                    distanceKm={distanceFor(ev)}
                    busy={busyId === ev.id}
                    onOpen={(e) => openEvent(e.id, { from: backTo, onChanged: load })}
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
                  onOpen={(e) => openEvent(e.id, { from: backTo, onChanged: load })}
                  onToggleInterested={toggleInterested}
                />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
