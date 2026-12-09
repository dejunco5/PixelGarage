import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Loader2, MapPin, Calendar, Users, Star, Link as LinkIcon, Flag,
  Pencil, Trash2, User, Repeat, CalendarPlus, MapPinCheck, CheckCircle2, ShieldCheck,
} from "lucide-react";
import api, { formatApiError, mediaUrl } from "@/lib/api";
import { SkeletonCard } from "@/components/Skeleton";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { useConfirm } from "@/context/ConfirmContext";
import { announceBadges } from "@/lib/badges";
import { eventWhenLong, eventStart, eventEnd, eventViewerEquiv, recurrenceLabel, eventTypeIcon } from "@/lib/eventUtils";
import { FRAME_CLASS } from "@/lib/frames";
import EventForm from "@/components/EventForm";
import ShareMenu from "@/components/ShareMenu";
import ReportDialog from "@/components/ReportDialog";

export default function EventDetail({ eventId, onChanged, onClose }) {
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const confirm = useConfirm();
  const navigate = useNavigate();
  const [ev, setEv] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [checking, setChecking] = useState(false);
  const [editing, setEditing] = useState(false);
  const [showReport, setShowReport] = useState(false);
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
    if (isGuest) return promptSignup("Create a free account to save events you're interested in.");
    setBusy(true);
    try {
      const { data } = await api.post(`/events/${ev.id}/interested`);
      setEv((e) => ({ ...e, is_interested: data.is_interested, interested_count: data.interested_count }));
      onChanged?.();
    } catch {
      toast.error("Couldn't update. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const doCheckin = async () => {
    if (isGuest) return promptSignup("Create a free account to check in to events.");
    if (ev.is_checked_in) {
      setChecking(true);
      try {
        const { data } = await api.delete(`/events/${ev.id}/checkin`);
        setEv((e) => ({ ...e, is_checked_in: false, checkin_count: data.checkin_count }));
        onChanged?.();
      } catch {
        toast.error("Couldn't update check-in.");
      } finally {
        setChecking(false);
      }
      return;
    }
    setChecking(true);
    const send = async (coords) => {
      try {
        const { data } = await api.post(`/events/${ev.id}/checkin`, coords || {});
        toast.success(data.verified ? "Checked in — verified on-site!" : "Checked in! You're on the list.");
        announceBadges(data.new_badges);
        await fetchEvent();
        onChanged?.();
      } catch (e) {
        toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't check in. Try again."));
      } finally {
        setChecking(false);
      }
    };
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => send({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
        () => send(null),
        { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
      );
    } else {
      send(null);
    }
  };

  const addToCalendar = () => {
    const base = process.env.REACT_APP_BACKEND_URL;
    window.open(`${base}/api/events/${ev.id}/ics`, "_blank", "noopener,noreferrer");
  };

  const report = () => {
    if (isGuest) return promptSignup("Create a free account to report events.");
    setShowReport(true);
  };

  const remove = async () => {
    const admin = !ev.is_mine;
    const ok = await confirm({
      title: admin ? "Delete this event? (admin)" : "Delete this event?",
      description: admin
        ? `“${ev.title}” will be permanently deleted from ${ev.creator_name || "this user"}'s account. This can't be undone.`
        : `“${ev.title}” will be permanently deleted. This can't be undone.`,
      confirmText: "Delete",
      destructive: admin || undefined,
      holdToConfirm: admin || undefined,
    });
    if (!ok) return;
    try {
      await api.delete(`/events/${ev.id}`);
      toast.success("Event deleted");
      onChanged?.();
      if (onClose) onClose();
      else navigate("/feed?view=events");
    } catch {
      toast.error("Couldn't delete the event.");
    }
  };

  if (loading) return <div className="p-2"><SkeletonCard className="min-h-96" /></div>;
  if (!ev) return <div className="card-cozy p-10 text-center font-nunito text-muted-foreground">Event not found.</div>;

  return (
    <div data-testid="event-detail" className="overflow-hidden rounded-2xl border-[3px] border-foreground/15 bg-card shadow-[4px_4px_0_0_hsl(var(--foreground)/0.1)]">
      <div className="flex items-center gap-2 border-b-2 border-foreground/10 bg-muted/40 px-5 py-2.5">
        {(() => { const TypeIcon = eventTypeIcon(ev.type); return <TypeIcon className="h-4 w-4" style={{ color: "hsl(var(--event-pin))" }} />; })()}
        <span className="font-vt323 text-[13px] uppercase tracking-[0.15em]" style={{ color: "hsl(var(--event-pin))" }}>{ev.type}</span>
        {ev.is_past && <span className="ml-auto rounded-full border border-border bg-muted px-2 py-0.5 font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground">Ended</span>}
      </div>

      <div className="p-5">
        <h1 className="font-fredoka text-2xl font-bold text-foreground">{ev.title}</h1>

        <div className="mt-3 space-y-2 font-nunito text-sm text-foreground/85">
          <p className="flex items-center gap-2"><Calendar className="h-4 w-4 text-primary" /> {eventWhenLong(eventStart(ev), eventEnd(ev), ev.event_tz)}</p>
          {eventViewerEquiv(eventStart(ev), ev.event_tz) && (
            <p className="pl-6 text-xs text-muted-foreground">{eventViewerEquiv(eventStart(ev), ev.event_tz)} your time</p>
          )}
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
                <img src={mediaUrl(ev.creator_picture)} alt="" className={`h-6 w-6 rounded-full object-cover ${FRAME_CLASS[ev.creator_avatar_frame] || ""}`} />
              ) : (
                <span className={`flex h-6 w-6 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[ev.creator_avatar_frame] || ""}`}>
                  <User className="h-3 w-3" />
                </span>
              )}
              <span className="font-fredoka font-semibold text-foreground hover:text-primary">{ev.creator_name}</span>
            </button>
          </p>
          <p className="flex items-center gap-2"><Users className="h-4 w-4 text-primary" /> {ev.interested_count} interested</p>
          {ev.url && /^https?:\/\//i.test(ev.url) && (
            <p className="flex items-center gap-2"><LinkIcon className="h-4 w-4 text-primary" />
              <a href={ev.url} target="_blank" rel="noreferrer" className="truncate text-primary underline-offset-2 hover:underline">{ev.url}</a>
            </p>
          )}
        </div>

        {ev.description && <p className="mt-4 whitespace-pre-line border-t-2 border-dashed border-border pt-3 font-nunito text-sm text-foreground/80">{ev.description}</p>}

        {(ev.can_checkin || ev.checkin_count > 0) && (
          <div data-testid="event-checkin-section" className="mt-5 rounded-xl border-2 border-primary/30 bg-primary/5 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="flex items-center gap-1.5 font-fredoka text-sm font-bold text-foreground">
                  <MapPinCheck className="h-4 w-4 text-primary" />
                  {ev.can_checkin ? "Happening now — check in!" : "Attendees"}
                </p>
                <p className="mt-0.5 font-nunito text-xs text-muted-foreground" data-testid="event-checkin-count">
                  {ev.checkin_count > 0
                    ? `${ev.checkin_count} ${ev.checkin_count === 1 ? "person" : "people"} checked in`
                    : "Be the first to check in."}
                </p>
              </div>
              {ev.can_checkin && (
                <button
                  data-testid="event-checkin-btn"
                  onClick={doCheckin}
                  disabled={checking}
                  className={`flex items-center gap-1.5 rounded-lg border-2 px-4 py-2 font-fredoka text-sm font-bold transition-colors disabled:opacity-60 ${
                    ev.is_checked_in ? "border-primary bg-primary text-primary-foreground" : "border-primary/50 bg-primary/10 text-primary hover:bg-primary/20"
                  }`}
                >
                  {checking ? <Loader2 className="h-4 w-4 animate-spin" /> : (ev.is_checked_in ? <CheckCircle2 className="h-4 w-4" /> : <MapPinCheck className="h-4 w-4" />)}
                  {ev.is_checked_in ? "You're here" : "I'm here"}
                </button>
              )}
            </div>
            {ev.checkins?.length > 0 && (
              <div className="mt-3 flex items-center gap-1.5" data-testid="event-checkin-avatars">
                {ev.checkins.map((c, i) => (
                  <span key={c.user_id || i} className="relative" title={c.user_name}>
                    {c.user_picture ? (
                      <img src={mediaUrl(c.user_picture)} alt="" className={`h-8 w-8 rounded-full border-2 border-card object-cover ${FRAME_CLASS[c.user_avatar_frame] || ""}`} />
                    ) : (
                      <span className={`flex h-8 w-8 items-center justify-center rounded-full border-2 border-card bg-primary/15 text-primary ${FRAME_CLASS[c.user_avatar_frame] || ""}`}><User className="h-4 w-4" /></span>
                    )}
                    {c.verified && (
                      <ShieldCheck className="absolute -bottom-1 -right-1 h-3.5 w-3.5 rounded-full bg-card text-primary" />
                    )}
                  </span>
                ))}
                {ev.checkin_count > ev.checkins.length && (
                  <span className="ml-1 font-nunito text-xs text-muted-foreground">+{ev.checkin_count - ev.checkins.length}</span>
                )}
              </div>
            )}
          </div>
        )}

        <div className="mt-5 flex flex-wrap gap-2">
          <button data-testid="event-detail-interested" onClick={toggleInterested} disabled={busy}
            className={`flex items-center gap-1.5 rounded-lg border-2 px-4 py-2 font-fredoka text-sm font-bold transition-colors disabled:opacity-60 ${
              ev.is_interested ? "border-primary bg-primary text-primary-foreground" : "border-primary/50 bg-primary/10 text-primary hover:bg-primary/20"
            }`}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Star className={`h-4 w-4 ${ev.is_interested ? "fill-current" : ""}`} />}
            {ev.is_interested ? "Interested" : "I'm interested"}
          </button>
          <ShareMenu
            testid="event-detail-share"
            menuTestid="event-share-menu"
            label="Share"
            url={`${window.location.origin}/events/${ev.id}`}
            title={ev.title}
            text={`Check out "${ev.title}" on Art Garage`}
          />
          <button data-testid="event-detail-calendar" onClick={addToCalendar} className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm"><CalendarPlus className="h-4 w-4" /> Add to calendar</button>
          {ev.is_mine ? (
            <>
              <button data-testid="event-detail-edit" onClick={() => setEditing(true)} className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm"><Pencil className="h-4 w-4" /> Edit</button>
              <button data-testid="event-detail-delete" onClick={remove} className="flex items-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-4 py-2 font-fredoka text-sm font-semibold text-destructive hover:bg-destructive hover:text-destructive-foreground"><Trash2 className="h-4 w-4" /> Delete</button>
            </>
          ) : (
            <>
              <button data-testid="event-detail-report" onClick={report} className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm text-muted-foreground"><Flag className="h-4 w-4" /> Report</button>
              {user?.is_admin && !isGuest && (
                <button data-testid="event-detail-admin-delete" onClick={remove} className="flex items-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-4 py-2 font-fredoka text-sm font-semibold text-destructive hover:bg-destructive hover:text-destructive-foreground"><Trash2 className="h-4 w-4" /> Delete (admin)</button>
              )}
            </>
          )}
        </div>
      </div>

      <EventForm open={editing} onOpenChange={setEditing} event={ev} onSaved={(d) => { setEv(d); onChanged?.(); }} />
      <ReportDialog open={showReport} onClose={() => setShowReport(false)} targetType="event" targetId={ev.id} targetLabel={ev.title} />
    </div>
  );
}
