import { useEffect, useState } from "react";
import { Check, Loader2, Trash2 } from "lucide-react";
import { toast } from "sonner";
import api, { mediaUrl, formatApiError } from "@/lib/api";

// Host recap editor (ended events, Manage): a note ≤280 chars + up to 4 of the event's photos.
export default function EventRecapEditor({ ev, onSaved, onClose }) {
  const [note, setNote] = useState(ev.host_recap?.note || "");
  const [picked, setPicked] = useState(ev.host_recap?.photo_ids || []);
  const [photos, setPhotos] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api.get(`/events/${ev.id}/photos`).then(({ data }) => setPhotos(data.photos || [])).catch(() => setPhotos([]));
  }, [ev.id]);
  const toggle = (id) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : p.length < 4 ? [...p, id] : p));
  const run = async (fn, okMsg) => {
    setBusy(true);
    try {
      const { data } = await fn();
      onSaved(data);
      toast.success(okMsg);
      onClose();
    } catch (e) {
      toast.error(e.response ? formatApiError(e.response.data?.detail) : "Couldn't save the recap. Please try again.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div data-testid="event-recap-editor" className="mt-4 rounded-xl border-2 border-border bg-card p-4">
      <p className="mb-2 font-fredoka text-sm font-semibold text-foreground">Recap note</p>
      <textarea data-testid="event-recap-note" value={note} onChange={(e) => setNote(e.target.value)} maxLength={280} rows={3}
        placeholder="How did it go? A line for everyone who was interested…"
        className="w-full resize-y rounded-xl border-2 border-border bg-background p-3 font-nunito text-sm text-foreground outline-none focus:border-primary" />
      <p className="mt-1 text-right font-nunito text-xs text-muted-foreground">{note.length}/280</p>
      <p className="mb-2 mt-3 font-fredoka text-sm font-semibold text-foreground">Favourite photos ({picked.length}/4)</p>
      {photos === null ? (
        <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
      ) : photos.length ? (
        <div className="grid grid-cols-4 gap-2">
          {photos.map((p) => {
            const on = picked.includes(p.id);
            return (
              <button key={p.id} type="button" data-testid={`event-recap-photo-${p.id}`} aria-pressed={on} onClick={() => toggle(p.id)}
                className={`relative aspect-square overflow-hidden rounded-lg border-2 ${on ? "border-primary" : "border-border"}`}>
                <img src={mediaUrl(p.image)} alt="" className="h-full w-full object-cover" />
                {on && <span className="absolute right-1 top-1 rounded-full bg-primary p-0.5 text-primary-foreground"><Check className="h-3 w-3" /></span>}
              </button>
            );
          })}
        </div>
      ) : (
        <p className="font-nunito text-xs text-muted-foreground">No attendee photos yet.</p>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button type="button" data-testid="event-recap-save" disabled={busy || (!note.trim() && !picked.length)}
          onClick={() => run(() => api.put(`/events/${ev.id}/recap`, { note, photo_ids: picked }), "Recap saved")}
          className="btn-primary-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-50">
          {busy && <Loader2 className="h-4 w-4 animate-spin" />} Save recap
        </button>
        <button type="button" data-testid="event-recap-cancel" onClick={onClose} className="btn-ghost-cozy px-4 py-2 text-sm">Cancel</button>
        {ev.host_recap && (
          <button type="button" data-testid="event-recap-remove" disabled={busy}
            onClick={() => run(() => api.delete(`/events/${ev.id}/recap`), "Recap removed")}
            className="btn-danger-cozy flex items-center gap-1.5 px-4 py-2 text-sm">
            <Trash2 className="h-4 w-4" /> Remove recap
          </button>
        )}
      </div>
    </div>
  );
}
