import { toast } from "sonner";
import api from "@/lib/api";

// Mint a public share link for a record's SPRITE, then use the native share
// sheet if available, otherwise copy the link to the clipboard.
export async function shareSprite(recordId, { make, model } = {}) {
  let url;
  try {
    const { data } = await api.post(`/garage/${recordId}/share`);
    url = data.share_url;
  } catch (err) {
    if (!(err?.response?.status === 403 && err?.response?.data?.code === "demo_readonly")) {
      toast.error("Couldn't create a share link. Please try again.");
    }
    return;
  }

  const name = [make, model].filter(Boolean).join(" ") || "my vehicle";
  const title = `${name} · PixelGarage`;
  const text = `Check out my ${name} pixel sprite on PixelGarage!`;

  if (navigator.share) {
    try {
      await navigator.share({ title, text, url });
      return;
    } catch (err) {
      if (err?.name === "AbortError") return; // user dismissed the sheet
    }
  }

  try {
    await navigator.clipboard.writeText(url);
    toast.success("Share link copied to clipboard!");
  } catch {
    toast.info(url);
  }
}

// Mint a public collage link for a hand-picked set of sprites, then share it.
// Returns the page_url on success (so callers can offer a preview), else null.
export async function shareGarage(recordIds, { ownerName } = {}) {
  let data;
  try {
    ({ data } = await api.post("/garage/share-collage", { record_ids: recordIds }));
  } catch (err) {
    if (!(err?.response?.status === 403 && err?.response?.data?.code === "demo_readonly")) {
      toast.error(err?.response?.data?.detail || "Couldn't create a share link. Please try again.");
    }
    return null;
  }

  const url = data.share_url;
  const title = ownerName ? `${ownerName}'s pixel garage · PixelGarage` : "My pixel garage · PixelGarage";
  const text = "Check out my pixel garage on PixelGarage!";

  if (navigator.share) {
    try {
      await navigator.share({ title, text, url });
      return data.page_url;
    } catch (err) {
      if (err?.name === "AbortError") return data.page_url;
    }
  }

  try {
    await navigator.clipboard.writeText(url);
    toast.success("Garage share link copied to clipboard!");
  } catch {
    toast.info(url);
  }
  return data.page_url;
}
