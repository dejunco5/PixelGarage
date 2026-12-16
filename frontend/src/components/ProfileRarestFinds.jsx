import { useState } from "react";
import { Gem } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { DiscoverSection } from "@/components/DiscoverBlocks";
import { CompactCard, VehicleTitle, COMPACT_ROW_CLASS, COMPACT_ROW_ITEM } from "@/components/InfoBlocks";
import { CompactThumb } from "@/components/SimilarVehicles";
import RarityBadge from "@/components/RarityBadge";
import CommunityVehicleInfo from "@/components/CommunityVehicleInfo";

// Profile "Rarest Finds": the member's top rated vehicles (server sorts by rarity, then newest).
export default function ProfileRarestFinds({ vehicles, className = "" }) {
  const [open, setOpen] = useState(null);
  if (!vehicles?.length) return null;
  const openVehicle = (id) =>
    api.get(`/public/scan/${id}`).then(({ data }) => setOpen(data)).catch(() => toast.error("Couldn't open that vehicle"));
  return (
    <div className={className}>
      <DiscoverSection icon={Gem} title="Rarest Finds" kicker="rarest" testid="profile-rarest-finds">
        <div className={COMPACT_ROW_CLASS}>
          {vehicles.map((v) => (
            <CompactCard key={v.id} testid={`profile-rarest-${v.id}`} onClick={() => openVehicle(v.id)}
              className={COMPACT_ROW_ITEM} title={<VehicleTitle make={v.make} model={v.model} />}
              aria-label={`${v.make} ${v.model}`}
              thumb={<CompactThumb src={v.sprite_image || v.original_image} alt={`${v.make} ${v.model}`} contain />}>
              {v.rarity && <span className="block"><RarityBadge rarity={v.rarity} size="sm" /></span>}
            </CompactCard>
          ))}
        </div>
      </DiscoverSection>
      {open && <CommunityVehicleInfo item={open} onClose={() => setOpen(null)} onDeleted={() => setOpen(null)} />}
    </div>
  );
}
