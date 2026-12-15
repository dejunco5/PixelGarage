import { useState } from "react";
import { toast } from "sonner";
import api from "@/lib/api";
import { tierFromScore } from "@/lib/rarity";
import VehicleInfoOverlay from "@/components/VehicleInfoOverlay";

// The Garage vehicle info page, opened from Community (cards, spotlights, comment alerts).
// onChange lets the card that opened it keep the owner's edits for next time.
export default function CommunityVehicleInfo({ item, spotlight, originRect, focusComments, stacked, onClose, onDeleted, onChange }) {
  const [rec, setRec] = useState(item);
  const merge = (patch) => { setRec((r) => ({ ...r, ...patch })); onChange?.(patch); };
  const rarity = spotlight?.rarity || (rec.rarity_score != null ? {
    tier: tierFromScore(rec.rarity_score), score: rec.rarity_score, reason: rec.rarity_reason || null,
    kind: rec.is_toy ? "toy" : rec.is_fictional ? "fictional" : "",
  } : null);
  const remove = async (id) => {
    try {
      await api.delete(`/garage/${id}`);
      toast.success("Vehicle deleted");
      onDeleted?.(id);
    } catch {
      toast.error("Couldn't delete this vehicle.");
    }
  };
  return (
    <VehicleInfoOverlay
      records={[rec]}
      startId={rec.id}
      originRect={originRect}
      spotlight={{ [rec.id]: { ...(spotlight || {}), rarity } }}
      focusComments={focusComments}
      onClose={onClose}
      stacked={stacked}
      onDelete={remove}
      onNotesSaved={(id, notes) => merge({ notes })}
      onSpriteSaved={(id, sprite_image, art_style) => merge({ sprite_image, sprite_status: "ok", ...(art_style ? { art_style } : {}) })}
      onTraitsSaved={(id, traits) => merge({ traits })}
      onOwnedSaved={(id, owned) => merge({ owned })}
      onRecordScanned={(r) => merge(r)}
    />
  );
}
