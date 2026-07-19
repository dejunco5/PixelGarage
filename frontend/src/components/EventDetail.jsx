import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Loader2, MapPin, Calendar, Users, Star, Link as LinkIcon, Share2, Flag,
  Pencil, Trash2, User, Repeat, CalendarPlus,
} from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { eventWhenLong, eventStart, eventEnd, recurrenceLabel, eventTypeIcon } from "@/lib/eventUtils";
import EventForm from "@/components/EventForm";

export default function EventDetail({ eventId, onChanged, onClose }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [ev, setEv] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(false);
  const isGuest = user?.is_guest;
  const go = (to) => { onClose?.(); navigate(to); };

  const fetchEvent = useCallback(async () => {
    try {
      const { data } = await api.get(`/events/${eventId}`);
      setEv(data);
    } catch {
      setEv(false);
    } finally {
      setLoading(false);
    }
  }, [eventId]);

  useEffect(() => { fetchEvent(); }, [fetchEvent]);

  const toggleInterested = async () => {
    if (isGuest) return toast.info("Sign up to save events you're interested in.");
    setBusy(true);
    try {
      const { data } = await api.post(`/events/${ev.id}/interested`);
      setEv((e) => ({ ...e, is_interested: data.is_interested, interested_count: data.interested_count }));
      onChanged?.();
    } catch {
      toast.error("Couldn't update. Try again.");
    } finally {
      setBusy(false);
    }
  };

  const share = async () => {
    const link = `${window.location.origin}/events/${ev.id}`;
    try {
      if (navigator.share) await navigator.share({ title: ev.title, url: link });
      else { await navigator.clipboard.writeText(link); toast.success("Link copied!"); }
    } catch { /* dismissed */ }
  };

  const addToCalendar = () => {
    const base = process.env.REACT_APP_BACKEND_URL;
    window.open(`${base}/api/events/${ev.id}/ics`, "_blank", "noopener,noreferrer");
  };

  const report = async () => {
    if (isGuest) return toast.info("Sign up to report events.");
    try {
      await api.post(`/events/${ev.id}/report`, { reason: "" });
      toast.success("Thanks — we'll take a look.");
    } catch {
      toast.error("Couldn't submit report.");
    }
  };

  const remove = async () => {
    if (!window.confirm("Delete this event? This can't be undone.")) return;
    try {
      await api.delete(`/events/${ev.id}`);
      toast.success("Event deleted.");
      onChanged?.();
      if (onClose) onClose();
      else navigate("/feed?view=events");
    } catch {
      toast.error("Couldn't delete the event.");
    }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-7 w-7 animate-spin text-primary" /></div>;
  if (!ev) return <div className="card-cozy p-10 text-center font-nunito text-muted-foreground">Event not found.</div>;

  return (
    <div data-testid="event-detail" className="overflow-hidden rounded-2xl border-[3px] border-foreground/15 bg-card shadow-[4px_4px_0_0_hsl(var(--foreground)/0.1)]">
      <div className="flex items-center gap-2 border-b-2 border-foreground/10 bg-muted/40 px-5 py-2.5">
        {(() => { const TypeIcon = eventTypeIcon(ev.type); return <TypeIcon className="h-4 w-4" style={{ color: "hsl(var(--event-pin))" }} />; })()}
        <span className="font-vt323 text-sm uppercase tracking-[0.15em]" style={{ color: "hsl(var(--event-pin))" }}>{ev.type}</span>
        {ev.is_past && <span className="ml-auto rounded-full border border-border bg-muted px-2 py-0.5 font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground">Ended</span>}
      </div>

      <div className="p-5">
        <h1 className="font-fredoka text-2xl font-bold text-foreground">{ev.title}</h1>

        <div className="mt-3 space-y-2 font-nunito text-sm text-foreground/85">
          <p className="flex items-center gap-2"><Calendar className="h-4 w-4 text-primary" /> {eventWhenLong(eventStart(ev), eventEnd(ev))}</p>
          {ev.is_recurring && (
            <p data-testid="event-detail-recurrence" className="flex items-center gap-2 text-primary">
              <Repeat className="h-4 w-4" /> {recurrenceLabel(ev.recurrence)}
            </p>
          )}
          <p className="flex items-start gap-2"><MapPin className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <span>
              {ev.location?.name}
              {ev.location?.address && <span className="block text-foreground/70">{ev.location.address}</span>}
              <button onClick={() => go(`/map?lat=${ev.location?.lat}&lng=${ev.location?.lng}&eid=${ev.id}`)} className="text-primary underline-offset-2 hover:underline" data-testid="event-detail-view-map">View on map</button>
            </span>
          </p>
          <p className="flex items-center gap-2">
            <span className="flex items-center gap-1 text-foreground/70"><User className="h-4 w-4 text-primary" /> Hosted by</span>
            <button
              data-testid="event-detail-host"
              onClick={() => ev.creator_id && go(`/u/${ev.creator_id}`)}
              disabled={!ev.creator_id}
              className="flex items-center gap-1.5 disabled:cursor-default"
            >
              {ev.creator_picture ? (
                <img src={ev.creator_picture} alt="" className="h-6 w-6 rounded-full object-cover" />
              ) : (
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary/15 text-primary">
                  <User className="h-3 w-3" />
                </span>
              )}
              <span className="font-fredoka font-semibold text-foreground hover:text-primary">{ev.creator_name}</span>
            </button>
          </p>
          <p className="flex items-center gap-2"><Users className="h-4 w-4 text-primary" /> {ev.interested_count} interested</p>
          {ev.url && (
            <p className="flex items-center gap-2"><LinkIcon className="h-4 w-4 text-primary" />
              <a href={ev.url} target="_blank" rel="noreferrer" className="truncate text-primary underline-offset-2 hover:underline">{ev.url}</a>
            </p>
          )}
        </div>

        {ev.description && <p className="mt-4 whitespace-pre-line border-t-2 border-dashed border-border pt-3 font-nunito text-sm text-foreground/80">{ev.description}</p>}

        <div className="mt-5 flex flex-wrap gap-2">
          <button data-testid="event-detail-interested" onClick={toggleInterested} disabled={busy}
            className={`flex items-center gap-1.5 rounded-lg border-2 px-4 py-2 font-fredoka text-sm font-bold transition-colors disabled:opacity-60 ${
              ev.is_interested ? "border-primary bg-primary text-primary-foreground" : "border-primary/50 bg-primary/10 text-primary hover:bg-primary/20"
            }`}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Star className={`h-4 w-4 ${ev.is_interested ? "fill-current" : ""}`} />}
            {ev.is_interested ? "Interested" : "I'm interested"}
          </button>
          <button data-testid="event-detail-share" onClick={share} className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm"><Share2 className="h-4 w-4" /> Share</button>
          <button data-testid="event-detail-calendar" onClick={addToCalendar} className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm"><CalendarPlus className="h-4 w-4" /> Add to calendar</button>
          {ev.is_mine ? (
            <>
              <button data-testid="event-detail-edit" onClick={() => setEditing(true)} className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm"><Pencil className="h-4 w-4" /> Edit</button>
              <button data-testid="event-detail-delete" onClick={remove} className="flex items-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-4 py-2 font-fredoka text-sm font-semibold text-destructive hover:bg-destructive hover:text-destructive-foreground"><Trash2 className="h-4 w-4" /> Delete</button>
            </>
          ) : (
            <button data-testid="event-detail-report" onClick={report} className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm text-muted-foreground"><Flag className="h-4 w-4" /> Report</button>
          )}
        </div>
      </div>

      <EventForm open={editing} onOpenChange={setEditing} event={ev} onSaved={(d) => { setEv(d); onChanged?.(); }} />
    </div>
  );
}
