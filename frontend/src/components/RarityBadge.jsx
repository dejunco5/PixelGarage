import { useState } from "react";
import { Circle, Gem, Sparkles, Crown, Info } from "lucide-react";
import { rarityMeta, rarityBlurb } from "@/lib/rarity";

const ICONS = { Circle, Gem, Sparkles, Crown };

export default function RarityBadge({ rarity, showBlurb = false, explain = false, size = "sm", testid }) {
  const [open, setOpen] = useState(false);
  if (!rarity || !rarity.tier) return null;
  const meta = rarityMeta(rarity.tier);
  const Icon = ICONS[meta.icon] || Gem;
  const pad =
    size === "md"
      ? "px-2.5 py-1 text-xs tracking-wide"
      : size === "xs"
      ? "px-1.5 py-0.5 text-[9px] tracking-normal"
      : "px-2 py-0.5 text-[10px] tracking-wide";
  const iconSz = size === "md" ? "h-3.5 w-3.5" : size === "xs" ? "h-2.5 w-2.5" : "h-3 w-3";

  const pill = (
    <span
      data-testid={testid || `rarity-${rarity.tier}`}
      className={`flex shrink-0 items-center gap-1 rounded-full border-2 font-fredoka font-bold uppercase shadow-md ring-1 ring-black/10 ${pad} ${meta.cls}`}
    >
      <Icon className={iconSz} />
      {meta.label}
    </span>
  );

  if (explain) {
    const hasInfo = rarity.reason || rarity.score != null;
    return (
      <span className="relative inline-flex items-center gap-1.5">
        {pill}
        {hasInfo && (
          <button
            type="button"
            data-testid={`${testid || "rarity"}-explain`}
            aria-label="Why this rarity?"
            aria-expanded={open}
            onClick={() => setOpen((v) => !v)}
            className="flex h-6 w-6 items-center justify-center rounded-full border-2 border-border bg-card text-muted-foreground transition-colors hover:border-primary hover:text-primary"
          >
            <Info className="h-3.5 w-3.5" />
          </button>
        )}
        {open && hasInfo && (
          <>
            <button
              type="button"
              aria-hidden="true"
              tabIndex={-1}
              className="fixed inset-0 z-40 cursor-default"
              onClick={() => setOpen(false)}
            />
            <div
              data-testid={`${testid || "rarity"}-popover`}
              className="absolute left-0 top-full z-50 mt-2 w-60 rounded-xl border-2 border-border bg-card p-3 text-left shadow-xl"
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
              {rarity.reason && (
                <p className="mt-2 font-nunito text-xs leading-snug text-foreground">{rarity.reason}</p>
              )}
              <p className="mt-2 font-nunito text-[10px] leading-snug text-muted-foreground">
                AI estimate of how rare &amp; collectible this vehicle is in the real world.
              </p>
            </div>
          </>
        )}
      </span>
    );
  }

  return (
    <span className="flex items-center gap-1.5">
      {pill}
      {showBlurb && (
        <span className="font-nunito text-xs text-muted-foreground">{rarityBlurb(rarity)}</span>
      )}
    </span>
  );
}
