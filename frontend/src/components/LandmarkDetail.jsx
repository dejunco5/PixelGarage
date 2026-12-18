import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Loader2, MapPinCheck, Stamp, BookOpen, Info, User, ExternalLink, EyeOff, Eye } from "lucide-react";
import { useConfirm } from "@/context/ConfirmContext";
import api, { formatApiError, mediaUrl } from "@/lib/api";
import { SkeletonCard } from "@/components/Skeleton";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { FRAME_CLASS } from "@/lib/frames";
import ShareMenu from "@/components/ShareMenu";
import ReactionBar from "@/components/ReactionBar";
import SignUpNudge from "@/components/SignUpNudge";
import LandmarkPhotos from "@/components/LandmarkPhotos";
import { LandmarkImage, PhotoCredit } from "@/components/LandmarkMedia";
import { StampMoment } from "@/components/PassportStamp";
import { announceBadges } from "@/lib/badges";
import { categoryOf, placeLine } from "@/lib/landmarks";
import { PersonCredit, InfoTitle, InfoDetails, InfoDetail, InfoPills, InfoPill, InfoSection, PeopleRow, ManageSection, ManageButtons, INFO_ACTION_CLASS, INFO_DATE_CLASS, InfoPlace, InfoComments, LoreList, INFO_DIVIDER_BOTTOM } from "@/components/InfoBlocks";
import RelativeDate from "@/components/RelativeDate";

const checkinDate = (iso) => new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });

// Who's checked in: avatars of public members (private members are counted, never shown) and the total.
function CheckinPeople({ lm }) {
  if (!lm.checkin_count) return <span data-testid="landmark-people-empty" className="font-nunito text-detail text-muted-foreground">No check-ins yet</span>;
  return (
    <div data-testid="landmark-people" className="flex min-w-0 items-center gap-1.5">
      {lm.checkins.map((c) => (
        <span key={c.user_id} title={c.user_name} data-testid={`landmark-person-${c.user_id}`}>
          {c.user_picture ? (
            <img src={mediaUrl(c.user_picture)} alt="" className={`h-8 w-8 rounded-full border-2 border-card object-cover ${FRAME_CLASS[c.user_avatar_frame] || ""}`} />
          ) : (
            <span className={`flex h-8 w-8 items-center justify-center rounded-full border-2 border-card bg-muted text-foreground ${FRAME_CLASS[c.user_avatar_frame] || ""}`}><User className="icon-md" /></span>
          )}
        </span>
      ))}
      <span data-testid="landmark-checkin-count" className="ml-1 font-nunito text-detail text-muted-foreground">
        {lm.checkin_count.toLocaleString()} checked in
      </span>
    </div>
  );
}

// "Suggested by <member>" on member landmarks; private members are counted, not named.
function SuggestedBy({ lm, go }) {
  const s = lm.suggested_by;
  if (!s) return null;
  const name = s.deleted ? "A deleted member" : s.private ? "A private member" : s.name;
  return (
    <PersonCredit label="Suggested by" testid="landmark-suggested-by" name={name} picture={s.picture}
      onOpen={s.user_id ? () => go(`/u/${s.user_id}`) : undefined} />
  );
}

const FACT_LABELS = { opened: "Opened", length: "Length", altitude: "Altitude", capacity: "Capacity", codes: "Airport Codes",
  heritage: "Heritage Listing", operator: "Operator" };

// About (REQ-350): the Wikipedia summary with its credit, or the curated/suggested reason or generated line.
function About({ lm }) {
  if (!lm.about && !lm.enwiki) return null;
  const wiki = lm.about_source === "wikipedia";
  return (
    <InfoSection icon={Info} title="About" testid="landmark-about">
      {lm.about && <p data-testid="landmark-about-text" className="font-nunito text-body leading-relaxed text-foreground/80">{lm.about}</p>}
      {wiki && <p data-testid="landmark-about-credit" className="mt-2 font-data text-fine text-muted-foreground">From Wikipedia · CC BY-SA 4.0</p>}
      {lm.enwiki && (
        <a href={lm.enwiki} target="_blank" rel="noreferrer noopener" data-testid="landmark-wikipedia"
          className="mt-2 inline-flex items-center gap-1.5 font-nunito text-body text-primary underline-offset-2 hover:underline">
          <BookOpen className="icon-md" /> Read more on Wikipedia <ExternalLink className="icon-sm" />
        </a>
      )}
    </InfoSection>
  );
}

// More info (REQ-351): Wikidata facts in the Garage Lore style; nothing when there are none.
function MoreInfo({ facts }) {
  const shown = (facts || []).filter((f) => f.key !== "website");
  if (!shown.length) return null;
  const items = shown.map((f) => ({
    key: f.key, testid: `landmark-fact-${f.key}`,
    content: (
      <p><span className="font-fredoka font-semibold">{FACT_LABELS[f.key] || f.label}</span>{" · "}
        {f.href ? <a href={f.href} target="_blank" rel="noreferrer noopener nofollow" className="text-primary underline-offset-2 hover:underline">{f.value}</a> : f.value}
      </p>
    ),
  }));
  return (
    <InfoSection icon={BookOpen} title="More Info" testid="landmark-more-info">
      <LoreList testid="landmark-facts" items={items} />
      <div data-testid="landmark-more-info-divider" className={`pt-6 ${INFO_DIVIDER_BOTTOM}`} />
    </InfoSection>
  );
}

// Admin hide / restore (REQ-352/354), with confirmation.
function useHide(lm, setLm, onChanged) {
  const confirm = useConfirm();
  return async () => {
    const hide = !lm.hidden;
    const ok = await confirm(hide
      ? { title: "Hide this landmark?", description: `${lm.name} will disappear from the map, the Encyclopedia, Community and search, and won't take check-ins. Members keep their stamps, XP and badges. You can restore it later.`, confirmText: "Hide", destructive: true }
      : { title: "Restore this landmark?", description: `${lm.name} will be back everywhere, with its check-ins and hearts.`, confirmText: "Restore" });
    if (!ok) return;
    try {
      await api.post(`/admin/landmarks/${lm.id}/${hide ? "hide" : "restore"}`);
      setLm((x) => ({ ...x, hidden: hide }));
      toast.success(hide ? "Landmark hidden" : "Landmark restored");
      onChanged?.();
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't update the landmark. Please try again."));
    }
  };
}

function useCheckin(lm, setLm, onChanged) {
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const [checking, setChecking] = useState(false);
  const [stamp, setStamp] = useState(null);
  const send = async (coords) => {
    try {
      const { data } = await api.post(`/landmarks/${lm.id}/checkin`, coords);
      setLm((x) => ({ ...x, is_checked_in: true, my_checkin_at: data.checked_in_at, checkin_count: data.checkin_count, checkins: data.checkins }));
      setStamp({ ...data.stamp, landmark_id: lm.id });
      toast.success(`Checked in · +${data.xp_gained || 25} XP`);
      announceBadges(data.new_badges);
      onChanged?.();
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't check in. Please try again."));
    } finally {
      setChecking(false);
    }
  };
  const start = () => {
    if (!user || user.is_guest) return promptSignup("Create a free account to check in at landmarks and fill your passport.");
    if (!navigator.geolocation) return toast.error("Checking in needs your location. Your browser can't share it.");
    setChecking(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => send({ lat: pos.coords.latitude, lng: pos.coords.longitude, accuracy: pos.coords.accuracy }),
      () => { setChecking(false); toast.error("Checking in needs your location. Allow location access and try again."); },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  };
  return { checking, start, stamp, clearStamp: () => setStamp(null) };
}

export default function LandmarkDetail({ landmarkId, onChanged, onClose }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [lm, setLm] = useState(null);
  const load = useCallback(() => {
    api.get(`/landmarks/${landmarkId}`).then(({ data }) => setLm(data)).catch(() => setLm(false));
  }, [landmarkId]);
  useEffect(() => { load(); }, [load]);
  const { checking, start, stamp, clearStamp } = useCheckin(lm || {}, setLm, onChanged);
  const toggleHidden = useHide(lm || {}, setLm, onChanged);

  if (lm === null) return <div className="p-2"><SkeletonCard className="min-h-96" /></div>;
  if (!lm) return <div className="card-cozy p-10 text-center font-nunito text-muted-foreground">Landmark not found.</div>;
  const cat = categoryOf(lm.category);
  const mapUrl = `/map?lat=${lm.lat}&lng=${lm.lng}&lid=${lm.id}`;
  const go = (to) => { onClose?.(); navigate(to); };

  return (
    <div data-testid="landmark-detail">
      {lm.hidden && (
        <p data-testid="landmark-hidden-notice" className="mb-4 flex items-center gap-2 rounded-xl border-2 border-warning/50 bg-warning/10 p-3 font-nunito text-detail text-foreground">
          <EyeOff className="icon-md shrink-0 text-warning" /> Hidden from members. Only admins can see this page.
        </p>
      )}
      {/* 1 Media */}
      <div className="overflow-hidden rounded-2xl border-2 border-border bg-muted">
        <LandmarkImage lm={lm} className="h-56 w-full sm:h-72" testid="landmark-detail-image" />
      </div>
      <PhotoCredit photo={lm.photo} />

      {/* 2 People: who's checked in + hearts */}
      <PeopleRow testid="landmark-people-row" people={<div className="flex min-w-0 flex-col gap-3"><SuggestedBy lm={lm} go={go} /><CheckinPeople lm={lm} /></div>}
        hearts={<div data-vaul-no-drag><ReactionBar targetType="landmark" targetId={lm.id} counts={lm.reactions} myReaction={lm.my_reaction} testidPrefix="landmark" /></div>} />

      {/* 3 Title block: name, category pill, place */}
      <div className="mt-6">
        <InfoTitle testid="landmark-detail-name">{lm.name}</InfoTitle>
        <InfoPills>
          <InfoPill icon={cat.Icon} tone="primary" testid="landmark-detail-category">{cat.label}</InfoPill>
        </InfoPills>
        <InfoDetails className="mt-3">
          {(lm.my_checkin_at || placeLine(lm)) && (
            <InfoDetail icon={lm.my_checkin_at ? Stamp : undefined} testid="landmark-detail-place-line">
              {lm.my_checkin_at && <>Checked in{" "}<RelativeDate iso={lm.my_checkin_at} dateOnly testid="landmark-detail-date" className={INFO_DATE_CLASS} /></>}
              {lm.my_checkin_at && placeLine(lm) && " · "}
              {placeLine(lm) && <InfoPlace testid="landmark-detail-place" title="See this landmark on the map" onOpen={() => go(mapUrl)}>{placeLine(lm)}</InfoPlace>}
            </InfoDetail>
          )}
        </InfoDetails>
      </div>

      {/* 4 About + More info */}
      <About lm={lm} />
      <MoreInfo facts={lm.facts} />

      {/* 5 Check-in */}
      <InfoSection icon={MapPinCheck} title="Check-in" testid="landmark-checkin-block">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted p-4">
          <p data-testid="landmark-checkin-hint" className="min-w-0 flex-1 font-nunito text-detail text-muted-foreground">
            {lm.is_checked_in
              ? `Stamped on ${checkinDate(lm.my_checkin_at)}.`
              : `Be at ${lm.name} with location on to add it to your passport. You can check in once.`}
          </p>
          <button type="button" data-testid="landmark-checkin-btn" onClick={start} disabled={checking || lm.is_checked_in || lm.hidden}
            className={`${lm.is_checked_in ? "btn-ghost-cozy" : "btn-primary-cozy"} btn-md disabled:pointer-events-none ${lm.is_checked_in ? "" : "disabled:opacity-60"}`}>
            {checking ? <Loader2 className="icon-md animate-spin" /> : lm.is_checked_in ? <Stamp className="icon-md" /> : <MapPinCheck className="icon-md" />}
            {lm.is_checked_in ? "In your passport" : "Check in"}
          </button>
        </div>
      </InfoSection>
      <SignUpNudge testid="landmark-nudge" className="mt-5" message="Check in at landmarks, heart them and fill your passport with a free account." />

      <LandmarkPhotos landmarkId={lm.id} refreshKey={lm.is_checked_in ? 1 : 0} />

      {/* 6 Comments */}
      <InfoComments targetType="landmark" targetId={lm.id} />

      {/* 7 Manage: Share for admins and the member who suggested it (Phase 26); Hide / Restore for admins (Phase 28) */}
      {(lm.can_share || lm.is_admin) && !user?.is_guest && (
        <ManageSection testid="landmark-manage">
          <ManageButtons>
            {lm.can_share && !lm.hidden && (
              <ShareMenu testid="landmark-share" menuTestid="landmark-share-menu" label="Share landmark"
                url={`${window.location.origin}/landmarks/${lm.id}`} title={lm.name} text={`Check out ${lm.name} on Art Garage`}
                className={INFO_ACTION_CLASS} iconClassName="icon-md text-primary" menuAlign="left" />
            )}
            {lm.is_admin && (
              <button type="button" data-testid={lm.hidden ? "landmark-restore-btn" : "landmark-hide-btn"} onClick={toggleHidden} className={INFO_ACTION_CLASS}>
                {lm.hidden ? <Eye className="icon-md text-primary" /> : <EyeOff className="icon-md text-destructive" />}
                {lm.hidden ? "Restore landmark" : "Hide landmark"}
              </button>
            )}
          </ManageButtons>
        </ManageSection>
      )}
      {stamp && <StampMoment stamp={stamp} onDone={clearStamp} />}
    </div>
  );
}
