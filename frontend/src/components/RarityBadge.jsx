import { useState } from "react";
import { Circle, Gem, Sparkles, Crown, Flame } from "lucide-react";
import { Popover, PopoverTrigger, PopoverContent } from "@/components/ui/popover";
import { rarityMeta, rarityBlurb } from "@/lib/rarity";

const ICONS = { Circle, Gem, Sparkles, Crown, Flame };

// Rarity pill. When a score or reason is known, the pill itself opens the details.
export default function RarityBadge({ rarity, showBlurb = false, size = "sm", testid }) {
  const [open, setOpen] = useState(false);
  if (!rarity || !rarity.tier) return null;
  const meta = rarityMeta(rarity.tier);
  const Icon = ICONS[meta.icon] || Gem;
  const id = testid || `rarity-${rarity.tier}`;
  const hasInfo = Boolean(rarity.reason) || rarity.score != null;
  const pad =
    size === "md"
      ? "px-2.5 py-1 text-xs tracking-wide"
      : size === "xs"
      ? "px-1.5 py-0.5 text-[9px] tracking-normal"
      : "px-2 py-0.5 text-[10px] tracking-wide";
  const iconSz = size === "md" ? "h-3.5 w-3.5" : size === "xs" ? "h-2.5 w-2.5" : "h-3 w-3";
  const pillCls = `flex shrink-0 items-center gap-1 rounded-full border-2 font-fredoka font-bold uppercase shadow-md ring-1 ring-black/10 ${pad} ${meta.cls}`;
  const content = (
    <>
      <Icon className={iconSz} />
      {meta.label}
    </>
  );

  const pill = hasInfo ? (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        {/* span (not button): pills also sit inside clickable cards/buttons */}
        <span
          role="button"
          tabIndex={0}
          data-testid={id}
          aria-label={`${meta.label} rarity — see why`}
          aria-expanded={open}
          onClick={(e) => e.stopPropagation()}
          onKeyDown={(e) => {
            if (e.key !== "Enter" && e.key !== " ") return;
            e.preventDefault();
            e.stopPropagation();
            setOpen((v) => !v);
          }}
          className={`${pillCls} cursor-pointer transition-transform duration-150 hover:-translate-y-0.5 active:translate-y-0`}
        >
          {content}
        </span>
      </PopoverTrigger>
      <PopoverContent
        data-testid={`${id}-popover`}
        align="start"
        onClick={(e) => e.stopPropagation()}
        className="z-[2700] w-60 rounded-xl border-2 border-border bg-card p-3 text-left shadow-xl"
      >
        {rarity.score != null && (
          <>
            <div className="flex items-center justify-between">
              <span className="font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">Rarity</span>
              <span className="font-fredoka text-sm font-bold text-foreground">{rarity.score}/100</span>
            </div>
            <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-muted">
              <div className="h-full rounded-full bg-primary" style={{ width: `${Math.max(0, Math.min(100, rarity.score))}%` }} />
            </div>
          </>
        )}
        {rarity.reason && <p className="mt-2 font-nunito text-xs leading-snug text-foreground">{rarity.reason}</p>}
        <p className="mt-2 font-nunito text-[10px] leading-snug text-muted-foreground">
          AI estimate of how rare &amp; collectible this vehicle is in the real world.
        </p>
      </PopoverContent>
    </Popover>
  ) : (
    <span data-testid={id} className={pillCls}>
      {content}
    </span>
  );

  return (
    <span className="flex items-center gap-1.5">
      {pill}
      {showBlurb && <span className="font-nunito text-xs text-muted-foreground">{rarityBlurb(rarity)}</span>}
    </span>
  );
}
