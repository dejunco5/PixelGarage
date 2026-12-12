import { Circle, Gem, Sparkles, Crown, Flame } from "lucide-react";
import { RARITY_LADDER, rarityMeta } from "@/lib/rarity";

const ICONS = { Circle, Gem, Sparkles, Crown, Flame };

// All rarity levels, rarest first, with score range and bonus XP. `current` highlights one tier.
export default function RarityLadder({ current, compact = false, testid = "rarity-ladder" }) {
  return (
    <ul data-testid={testid} className={compact ? "grid gap-1" : "grid gap-2"}>
      {RARITY_LADDER.map(({ tier, min, max, xp }) => {
        const meta = rarityMeta(tier);
        const Icon = ICONS[meta.icon] || Gem;
        const here = tier === current;
        return (
          <li
            key={tier}
            data-testid={`${testid}-${tier}`}
            aria-current={here ? "true" : undefined}
            className={`flex items-center gap-2 rounded-lg border-2 ${compact ? "px-2 py-1" : "px-3 py-2"} ${
              here ? "border-primary bg-primary/10" : "border-transparent"
            }`}
          >
            <span className={`flex shrink-0 items-center gap-1 rounded-full border-2 px-2 py-0.5 font-fredoka text-[10px] font-bold uppercase tracking-wide ${meta.cls}`}>
              <Icon className="h-3 w-3" />
              {meta.label}
            </span>
            <span className={`font-nunito ${compact ? "text-[11px]" : "text-sm"} text-foreground`}>
              {min}–{max}
            </span>
            <span className={`ml-auto font-nunito ${compact ? "text-[11px]" : "text-sm"} text-muted-foreground`}>
              {xp ? `+${xp} XP` : "—"}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
