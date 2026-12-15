import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Loader2, MapPin, Calendar, Users, Star, Link as LinkIcon, Flag,
  Pencil, Trash2, User, Repeat, CalendarPlus, MapPinCheck, CheckCircle2, ShieldCheck, AlignLeft, Camera, Lock,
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
import EventPhotos from "@/components/EventPhotos";
import CommentsSection from "@/components/CommentsSection";
import ReactionBar from "@/components/ReactionBar";
import EventRecapEditor from "@/components/EventRecapEditor";
import SignUpNudge from "@/components/SignUpNudge";
import VisibilityPicker, { EVENT_VISIBILITY_HINTS } from "@/components/VisibilityPicker";
import { LivePill } from "@/components/EventCard";
import { InfoTitle, InfoDetails, InfoDetail, InfoPills, InfoPill, InfoActions, InfoSection, PeopleRow, ManageSection, ManageButtons, INFO_ACTION_CLASS } from "@/components/InfoBlocks";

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
  const [savingVis, setSavingVis] = useState(false);
  const [recapOpen, setRecapOpen] = useState(false);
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

  const saveVisibility = async (visibility) => {
    if (visibility === (ev.visibility || "public")) return;
    const prev = ev.visibility;
    setSavingVis(true);
    setEv((e) => ({ ...e, visibility }));
    try {
      await api.put(`/events/${ev.id}`, { visibility });
      toast.success(visibility === "private" ? "Event is now private — only people with the link can see it" : "Event is now public");
      onChanged?.();
    } catch {
      setEv((e) => ({ ...e, visibility: prev }));
      toast.error("Couldn't change who can see this event. Please try again.");
    } finally {
      setSavingVis(false);
    }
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

  const TypeIcon = eventTypeIcon(ev.type);
  const equiv = eventViewerEquiv(eventStart(ev), ev.event_tz);
  // The location name opens the event on the map (replaces the old "View on map" button).
  const mapUrl = ev.location?.lat != null && ev.location?.lng != null ? `/map?lat=${ev.location.lat}&lng=${ev.location.lng}&eid=${ev.id}` : null;
  const isAdminViewer = user?.is_admin && !isGuest;

  return (
    <div data-testid="event-detail">
      {/* 1 Media */}
      {ev.cover_image && (
        <div className="overflow-hidden rounded-2xl border-2 border-border bg-muted">
          <img src={mediaUrl(ev.cover_image)} alt="" data-testid="event-detail-cover" className="max-h-[50vh] w-full object-cover" />
        </div>
      )}

      {/* 2 People: credit + hearts, right under the media (top of page when there is none) */}
      <PeopleRow
        label="Hosted by"
        credit={{
          testid: "event-detail-host",
          name: ev.creator_name,
          picture: ev.creator_picture,
          frame: ev.creator_avatar_frame,
          onOpen: ev.creator_id ? () => go(`/u/${ev.creator_id}`) : undefined,
        }}
        hearts={(
          <div data-vaul-no-drag>
            <ReactionBar targetType="event" targetId={ev.id} counts={ev.reactions} myReaction={ev.my_reaction} ownerId={ev.creator_id} testidPrefix="event" />
          </div>
        )}
      />

      {/* 3 Title block */}
      <div className="mt-6">
        <InfoTitle>{ev.title}</InfoTitle>
        <InfoPills>
          <InfoPill icon={TypeIcon} tone="primary">{ev.type}</InfoPill>
          {ev.is_past && <InfoPill>Ended</InfoPill>}
          {ev.is_happening && !ev.is_past && <LivePill size="md" testid="event-detail-live" />}
          {ev.visibility === "private" && <InfoPill icon={Lock} testid="event-detail-private">Private</InfoPill>}
          <InfoPill icon={Users}>{ev.interested_count} interested</InfoPill>
        </InfoPills>
        <InfoDetails className="mt-3">
          <InfoDetail icon={Calendar} testid="event-detail-when">{eventWhenLong(eventStart(ev), eventEnd(ev), ev.event_tz)}</InfoDetail>
          {equiv && <InfoDetail sub>{equiv} your time</InfoDetail>}
          {ev.is_recurring && (
            <InfoDetail icon={Repeat} testid="event-detail-recurrence">{recurrenceLabel(ev.recurrence)}</InfoDetail>
          )}
          <InfoDetail icon={MapPin} testid="event-detail-location">
            {mapUrl ? (
              <span role="button" tabIndex={0} data-testid="event-detail-place" title="See this event on the map"
                onClick={(e) => { e.stopPropagation(); go(mapUrl); }}
                onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(mapUrl); } }}
                className="cursor-pointer text-foreground hover:text-primary hover:underline">
                {ev.location?.name}
              </span>
            ) : ev.location?.name}
            {ev.location?.address && <span className="block text-foreground/70">{ev.location.address}</span>}
          </InfoDetail>
          {ev.url && /^https?:\/\//i.test(ev.url) && (
            <InfoDetail icon={LinkIcon}>
              <a href={ev.url} target="_blank" rel="noreferrer" className="break-all text-primary underline-offset-2 hover:underline">{ev.url}</a>
            </InfoDetail>
          )}
        </InfoDetails>
      </div>

      {/* 4 Main actions (sharing lives in Manage) */}
      <InfoActions>
        <button data-testid="event-detail-interested" onClick={toggleInterested} disabled={busy}
          aria-pressed={Boolean(ev.is_interested)} className={INFO_ACTION_CLASS}>
          {busy ? <Loader2 className="h-4 w-4 animate-spin text-primary" /> : <Star className={`h-4 w-4 text-primary ${ev.is_interested ? "fill-current" : ""}`} />}
          {ev.is_interested ? "Interested" : "I'm interested"}
        </button>
        <button data-testid="event-detail-calendar" onClick={addToCalendar} className={INFO_ACTION_CLASS}><CalendarPlus className="h-4 w-4 text-primary" /> Add to calendar</button>
      </InfoActions>

      <SignUpNudge
        testid="event-detail-nudge"
        className="mt-5"
        message="Save events you're interested in, heart them, check in and share photos with a free account."
      />

      {/* 5 Content sections */}
      {ev.description && (
        <InfoSection icon={AlignLeft} title="Description" testid="event-description-section">
          <p className="whitespace-pre-line font-nunito text-sm leading-relaxed text-foreground/80">{ev.description}</p>
        </InfoSection>
      )}

      {ev.host_recap && (
        <InfoSection icon={Camera} title="Recap" testid="event-host-recap">
          {ev.host_recap.note && (
            <p data-testid="event-host-recap-note" className="whitespace-pre-line border-l-4 border-primary/60 pl-4 font-nunito text-sm leading-relaxed text-foreground">{ev.host_recap.note}</p>
          )}
          {ev.host_recap.photos?.length > 0 && (
            <div className="mt-3 grid grid-cols-4 gap-2">
              {ev.host_recap.photos.map((p) => (
                <img key={p.id} data-testid={`event-host-recap-photo-${p.id}`} src={mediaUrl(p.image)} alt="" className="aspect-square w-full rounded-lg border-2 border-border object-cover" />
              ))}
            </div>
          )}
        </InfoSection>
      )}

      <EventPhotos ev={ev} />

      {(ev.can_checkin || ev.checkin_count > 0) && (
        <InfoSection icon={MapPinCheck} title="Check-in" testid="event-checkin-block">
          <div data-testid="event-checkin-section" className="rounded-xl border-2 border-primary/30 bg-primary/5 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="font-fredoka text-sm font-bold text-foreground">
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
                  className={`btn-toggle-cozy gap-1.5 px-4 py-2 text-sm disabled:opacity-60${ev.is_checked_in ? " is-on" : ""}`}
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
        </InfoSection>
      )}

      {/* 6 Comments */}
      <CommentsSection targetType="event" targetId={ev.id} ownerLabel="Host" className="mt-8" />

      {/* 7 Manage */}
      <ManageSection testid="event-detail-manage">
        {ev.is_mine && (
          <div data-testid="event-manage-visibility-section">
            <p className="mb-2 font-fredoka text-sm font-semibold text-foreground">Who can see this event</p>
            <VisibilityPicker value={ev.visibility || "public"} onChange={saveVisibility} options={["private", "public"]}
              hints={EVENT_VISIBILITY_HINTS} disabled={savingVis} testid="event-manage-visibility" />
          </div>
        )}
        <ManageButtons>
          {ev.is_mine ? (
            <>
              <ShareMenu
                testid="event-detail-share"
                menuTestid="event-share-menu"
                label="Share"
                url={`${window.location.origin}/events/${ev.id}`}
                title={ev.title}
                text={`Check out "${ev.title}" on Art Garage`}
                className={INFO_ACTION_CLASS}
                iconClassName="h-4 w-4 text-primary"
                menuAlign="left"
              />
              {ev.is_past && !recapOpen && (
                <button data-testid="event-recap-btn" onClick={() => setRecapOpen(true)} className={INFO_ACTION_CLASS}>
                  <Camera className="h-4 w-4 text-primary" /> {ev.host_recap ? "Edit recap" : "Add recap"}
                </button>
              )}
              <button data-testid="event-detail-edit" onClick={() => setEditing(true)} className={INFO_ACTION_CLASS}><Pencil className="h-4 w-4 text-primary" /> Edit</button>
              <button data-testid="event-detail-delete" onClick={remove} className="btn-danger-cozy flex items-center gap-1.5 px-4 py-2 text-sm"><Trash2 className="h-4 w-4" /> Delete</button>
            </>
          ) : (
            <>
              <button data-testid="event-detail-report" onClick={report} className={`${INFO_ACTION_CLASS} text-muted-foreground hover:text-destructive`}><Flag className="h-4 w-4" /> Report</button>
              {isAdminViewer && (
                <button data-testid="event-detail-admin-delete" onClick={remove} className="btn-danger-cozy flex items-center gap-1.5 px-4 py-2 text-sm"><Trash2 className="h-4 w-4" /> Delete (admin)</button>
              )}
            </>
          )}
        </ManageButtons>
      </ManageSection>

      {recapOpen && ev.is_mine && ev.is_past && (
        <EventRecapEditor ev={ev} onSaved={(d) => { setEv((e) => ({ ...e, ...d, host_recap: d.host_recap })); onChanged?.(); }} onClose={() => setRecapOpen(false)} />
      )}
      <EventForm open={editing} onOpenChange={setEditing} event={ev} onSaved={(d) => { setEv(d); onChanged?.(); }} />
      <ReportDialog open={showReport} onClose={() => setShowReport(false)} targetType="event" targetId={ev.id} targetLabel={ev.title} />
    </div>
  );
}
