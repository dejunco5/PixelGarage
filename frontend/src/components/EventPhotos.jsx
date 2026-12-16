import { useEffect, useRef, useState } from "react";
import { SectionHeading } from "@/components/SectionHeading";
import { useLocation } from "react-router-dom";
import { toast } from "sonner";
import { Camera, Loader2, Trash2, Flag, User, ImagePlus, ChevronLeft, ChevronRight, Heart } from "lucide-react";
import { announceBadges } from "@/lib/badges";
import api, { mediaUrl, formatApiError } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import { downscaleImage } from "@/lib/image";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import ReportDialog from "@/components/ReportDialog";
import RelativeDate from "@/components/RelativeDate";
import CommentsSection from "@/components/CommentsSection";

const isHeic = (f) => /image\/hei(c|f)/i.test(f.type || "") || /\.(heic|heif)$/i.test(f.name || "");

async function toDataUrl(file) {
  let blob = file;
  if (isHeic(file)) {
    const { default: heic2any } = await import("heic2any");
    const out = await heic2any({ blob: file, toType: "image/jpeg", quality: 0.9 });
    blob = Array.isArray(out) ? out[0] : out;
  }
  return downscaleImage(blob, 1600);
}

// "Photos from the meet": checked-in attendees + the host add up to 10 photos each.
export default function EventPhotos({ ev, onCountChange }) {
  const { user } = useAuth();
  const confirm = useConfirm();
  const input = useRef(null);
  const [data, setData] = useState(null);
  const [uploading, setUploading] = useState(null); // {done, total}
  const [openIdx, setOpenIdx] = useState(null);
  const touchX = useRef(null);
  const photos = data?.photos || [];
  const open = openIdx != null ? photos[openIdx] : null;
  const setOpen = (p) => setOpenIdx(p ? photos.findIndex((x) => x.id === p.id) : null);
  const step = (d) => setOpenIdx((i) => (i == null || !photos.length ? i : (i + d + photos.length) % photos.length));
  const [reporting, setReporting] = useState(null);

  const load = () => api.get(`/events/${ev.id}/photos`).then(({ data: d }) => {
    setData(d);
    onCountChange?.(d.photos.length);
  }).catch(() => setData({ photos: [], can_add: false, failed: true }));
  // Deep link from a notification (?photo=<id>) opens that photo with its comments.
  const { search } = useLocation();
  const openedFor = useRef("");
  useEffect(() => {
    const want = new URLSearchParams(search).get("photo");
    const i = want && data ? data.photos.findIndex((p) => p.id === want) : -1;
    if (i >= 0 && openedFor.current !== search) {
      openedFor.current = search;
      setOpenIdx(i);
    }
  }, [search, data]);
  useEffect(() => { load(); }, [ev.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const pick = async (e) => {
    const files = Array.from(e.target.files || []).slice(0, data?.remaining || 0);
    e.target.value = "";
    if (!files.length) return;
    setUploading({ done: 0, total: files.length });
    let added = 0;
    for (const f of files) {
      try {
        const { data: res } = await api.post(`/events/${ev.id}/photos`, { image: await toDataUrl(f) });
        announceBadges(res.new_badges);
        added += 1;
      } catch (err) {
        toast.error(formatApiError(err.response?.data?.detail ?? "Couldn't add that photo."));
      }
      setUploading((u) => ({ ...u, done: u.done + 1 }));
    }
    setUploading(null);
    if (added) toast.success(added === 1 ? "Photo added" : `${added} photos added`);
    load();
  };

  const heart = async (p) => {
    if (!user || user.is_guest) return toast.info("Sign up to heart photos.");
    try {
      const { data: res } = await api.post(`/event-photos/${p.id}/heart`);
      setData((d) => ({ ...d, photos: d.photos.map((x) => (x.id === p.id ? { ...x, ...res } : x)) }));
    } catch {
      toast.error("Couldn't update. Please try again.");
    }
  };

  const remove = async (p) => {
    const ok = await confirm({ title: "Remove this photo?", description: "It will be removed from the event. This can't be undone.", confirmText: "Remove" });
    if (!ok) return;
    try {
      await api.delete(`/event-photos/${p.id}`);
      setOpenIdx(null);
      load();
    } catch {
      toast.error("Couldn't remove the photo. Please try again.");
    }
  };

  if (data?.failed) {
    return (
      <section data-testid="event-photos-error" className="mt-10 font-nunito text-body text-muted-foreground">
        Couldn't load photos from the meet. <button type="button" onClick={load} className="font-semibold text-primary hover:underline">Try again</button>
      </section>
    );
  }
  if (!data || (!data.photos.length && !data.can_add)) return null;
  const canRemove = (p) => user && (p.user_id === user.user_id || ev.is_mine || user.is_admin);

  return (
    <section data-testid="event-photos" className="mt-10">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <SectionHeading as="h2" kicker="photos" Icon={Camera} iconClass="text-muted-foreground">Photos from the meet
          {data.photos.length > 0 && <span className="font-data text-body text-muted-foreground">{data.photos.length}</span>}</SectionHeading>
        {data.can_add && (
          <>
            <input ref={input} type="file" accept="image/*" multiple className="hidden" onChange={pick} data-testid="event-photos-file" />
            <button type="button" data-testid="event-photos-add" disabled={!!uploading || !data.remaining}
              onClick={() => input.current?.click()} className="btn-ghost-cozy btn-md disabled:opacity-60">
              {uploading ? <Loader2 className="icon-md animate-spin" /> : <ImagePlus className="icon-md text-primary" />}
              {uploading ? `Adding ${uploading.done + 1} of ${uploading.total}…` : data.remaining ? `Add photos (${data.remaining} left)` : "Photo limit reached"}
            </button>
          </>
        )}
      </div>
      {data.photos.length === 0 ? (
        <p data-testid="event-photos-empty" className="font-nunito text-body text-muted-foreground">No photos yet. Were you there? Share a few shots from the meet.</p>
      ) : (
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-4" data-testid="event-photos-grid">
          {data.photos.map((p) => (
            <button key={p.id} type="button" data-testid={`event-photo-${p.id}`} onClick={() => setOpen(p)}
              className="tap-surface relative aspect-square overflow-hidden rounded-xl border-2 border-border bg-muted transition-transform hover:-translate-y-0.5">
              <img src={mediaUrl(p.image)} alt={`Photo by ${p.user_name}`} loading="lazy" className="h-full w-full object-cover" />
              {p.heart_count > 0 && (
                <span className="absolute bottom-1.5 right-1.5 flex items-center gap-1 rounded-full bg-card/85 px-1.5 py-0.5 font-fredoka text-fine font-semibold text-foreground backdrop-blur-sm">
                  <Heart className={`icon-sm ${p.my_heart ? "fill-primary text-primary" : ""}`} /> {p.heart_count}
                </span>
              )}
            </button>
          ))}
        </div>
      )}

      <Dialog open={!!open} onOpenChange={(o) => !o && setOpen(null)}>
        <DialogContent className="max-h-[94vh] max-w-3xl overflow-y-auto p-3" data-testid="event-photo-viewer"
          onKeyDown={(e) => { if (e.key === "ArrowLeft") step(-1); if (e.key === "ArrowRight") step(1); }}>
          <DialogTitle className="sr-only">Event photo</DialogTitle>
          {open && (
            <>
              <div className="relative"
                onTouchStart={(e) => { touchX.current = e.touches[0].clientX; }}
                onTouchEnd={(e) => {
                  const dx = e.changedTouches[0].clientX - (touchX.current ?? e.changedTouches[0].clientX);
                  touchX.current = null;
                  if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1);
                }}>
                <img key={open.id} src={mediaUrl(open.image)} alt="" data-testid="event-photo-large" className="max-h-[62vh] w-full select-none rounded-xl object-contain animate-in fade-in duration-200" />
                {photos.length > 1 && (
                  <>
                    <button type="button" data-testid="event-photo-prev" onClick={() => step(-1)} aria-label="Previous photo"
                      className="btn-ghost-cozy btn-icon absolute left-2 top-1/2 -translate-y-1/2">
                      <ChevronLeft className="icon-md" />
                    </button>
                    <button type="button" data-testid="event-photo-next" onClick={() => step(1)} aria-label="Next photo"
                      className="btn-ghost-cozy btn-icon absolute right-2 top-1/2 -translate-y-1/2">
                      <ChevronRight className="icon-md" />
                    </button>
                    <span data-testid="event-photo-position" className="absolute bottom-2 left-1/2 -translate-x-1/2 rounded-full bg-card/85 px-2.5 py-0.5 font-data text-body text-foreground">
                      {openIdx + 1} / {photos.length}
                    </span>
                  </>
                )}
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 px-1 pt-1">
                <span className="flex items-center gap-2">
                  {open.user_picture ? (
                    <img src={mediaUrl(open.user_picture)} alt="" className={`h-7 w-7 rounded-full object-cover ${FRAME_CLASS[open.user_avatar_frame] || ""}`} />
                  ) : (
                    <span className="flex h-7 w-7 items-center justify-center rounded-full bg-muted text-foreground"><User className="icon-sm" /></span>
                  )}
                  <span className="font-fredoka text-body font-semibold text-foreground">{open.user_name}</span>
                  <RelativeDate iso={open.created_at} testid="event-photo-date" className="font-nunito text-body text-secondary" />
                </span>
                <span className="flex gap-2">
                  {open.user_id !== user?.user_id ? (
                    <button type="button" data-testid="event-photo-heart" onClick={() => heart(open)} aria-pressed={!!open.my_heart}
                      className={`pill-cozy${open.my_heart ? " is-on" : ""}`}>
                      <Heart className={`icon-sm ${open.my_heart ? "fill-current" : ""}`} /> {open.heart_count || 0}
                    </button>
                  ) : open.heart_count > 0 && (
                    <span data-testid="event-photo-heart-count" className="flex items-center gap-1 px-2 font-fredoka text-detail font-semibold text-muted-foreground">
                      <Heart className="icon-sm" /> {open.heart_count}
                    </span>
                  )}
                  {user && !user.is_guest && open.user_id !== user.user_id && (
                    <button type="button" data-testid="event-photo-report" onClick={() => setReporting(open)} className="btn-ghost-cozy btn-sm text-muted-foreground hover:text-destructive">
                      <Flag className="icon-sm" /> Report
                    </button>
                  )}
                  {canRemove(open) && (
                    <button type="button" data-testid="event-photo-delete" onClick={() => remove(open)} className="btn-danger-cozy btn-sm">
                      <Trash2 className="icon-sm" /> Delete
                    </button>
                  )}
                </span>
              </div>
              <CommentsSection targetType="event_photo" targetId={open.id} className="mt-2 border-t-2 border-dashed border-border px-1 pt-3" />
            </>
          )}
        </DialogContent>
      </Dialog>
      <ReportDialog open={!!reporting} onClose={() => setReporting(null)} targetType="event_photo" targetId={reporting?.id} targetLabel="this photo" />
    </section>
  );
}
