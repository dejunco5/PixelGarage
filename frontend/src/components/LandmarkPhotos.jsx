import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Camera, Loader2, Plus, Trash2 } from "lucide-react";
import api, { formatApiError, mediaUrl } from "@/lib/api";
import { InfoSection, INFO_DIVIDER_TOP } from "@/components/InfoBlocks";

// Check-in photos: members who checked in add up to 5 each (stored in object storage, moderated like event photos).
export default function LandmarkPhotos({ landmarkId, refreshKey }) {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const input = useRef(null);
  const load = useCallback(() => {
    api.get(`/landmarks/${landmarkId}/photos`).then(({ data: d }) => setData(d)).catch(() => setData({ photos: [] }));
  }, [landmarkId]);
  useEffect(() => { load(); }, [load, refreshKey]);

  const upload = async (file) => {
    if (!file) return;
    setBusy(true);
    try {
      const form = new FormData();
      form.append("image", file);
      await api.post(`/landmarks/${landmarkId}/photos`, form);
      toast.success("Photo added");
      load();
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't add the photo. Please try again."));
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  };
  const remove = async (id) => {
    try {
      await api.delete(`/landmark-photos/${id}`);
      load();
    } catch {
      toast.error("Couldn't delete the photo.");
    }
  };

  if (!data || (!data.photos.length && !data.can_add)) return null;
  // Own dashed divider above (like Comments), so the line after More Info is never doubled (owner, 2026-12).
  return (
    <div data-testid="landmark-photos-divider" className={`mt-8 pt-6 [&>section]:mt-0 ${INFO_DIVIDER_TOP}`}>
    <InfoSection icon={Camera} title="Check-in Photos" testid="landmark-photos">
      {data.photos.length > 0 && (
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
          {data.photos.map((p) => (
            <div key={p.id} className="relative">
              <img data-testid={`landmark-photo-${p.id}`} src={mediaUrl(p.image)} alt="" title={p.user_name || "A member"}
                className="aspect-square w-full rounded-lg border-2 border-border object-cover" />
              {p.mine && (
                <button type="button" data-testid={`landmark-photo-delete-${p.id}`} onClick={() => remove(p.id)} aria-label="Delete photo"
                  className="btn-ghost-cozy btn-icon-sm absolute right-1 top-1 bg-card/90">
                  <Trash2 className="icon-md" />
                </button>
              )}
            </div>
          ))}
        </div>
      )}
      {data.can_add && data.remaining > 0 && (
        <>
          <input ref={input} type="file" accept="image/*" className="hidden" data-testid="landmark-photo-input"
            onChange={(e) => upload(e.target.files?.[0])} />
          <button type="button" data-testid="landmark-photo-add" disabled={busy} onClick={() => input.current?.click()}
            className={`btn-ghost-cozy btn-md ${data.photos.length ? "mt-3" : ""}`}>
            {busy ? <Loader2 className="icon-md animate-spin" /> : <Plus className="icon-md text-primary" />} Add a photo
          </button>
        </>
      )}
    </InfoSection>
    </div>
  );
}
