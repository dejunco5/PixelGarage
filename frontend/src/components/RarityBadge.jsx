import { Circle, Gem, Sparkles, Crown } from "lucide-react";
import { rarityMeta, rarityBlurb } from "@/lib/rarity";

const ICONS = { Circle, Gem, Sparkles, Crown };

export default function RarityBadge({ rarity, showBlurb = false, size = "sm", testid }) {
  if (!rarity || !rarity.tier) return null;
  const meta = rarityMeta(rarity.tier);
  const Icon = ICONS[meta.icon] || Gem;
  const pad = size === "md" ? "px-2.5 py-1 text-xs" : "px-2 py-0.5 text-[10px]";
  const iconSz = size === "md" ? "h-3.5 w-3.5" : "h-3 w-3";
  return (
    <span className="flex items-center gap-1.5">
      <span
        data-testid={testid || `rarity-${rarity.tier}`}
        title={`${meta.label} — ${rarityBlurb(rarity)}`}
        className={`flex shrink-0 items-center gap-1 rounded-full border-2 font-fredoka font-bold uppercase tracking-wide shadow-md ring-1 ring-black/10 ${pad} ${meta.cls}`}
      >
        <Icon className={iconSz} />
        {meta.label}
      </span>
      {showBlurb && (
        <span className="font-nunito text-xs text-muted-foreground">{rarityBlurb(rarity)}</span>
      )}
    </span>
  );
}
