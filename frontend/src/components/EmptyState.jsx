import { Lock } from "lucide-react";

// Cozy empty state with the Art Garage illustration, in a chunky card.
// Variants:
//   default  — full illustration (nothing here yet)
//   locked   — full illustration + lock badge (sign-up gated)
//   filtered — compact illustration (no search/filter results)
export default function EmptyState({ title, description, testid, children, variant = "default", compactOnPhone = false }) {
  const filtered = variant === "filtered";
  const locked = variant === "locked";
  const mascotSz = filtered ? "h-16 w-16" : "h-28 w-28";

  return (
    <div
      data-testid={testid || "empty-state"}
      className={`card-cozy flex flex-col items-center justify-center text-center ${compactOnPhone ? "px-4 sm:px-6" : "px-6"} ${
        compactOnPhone ? "py-6 sm:py-10" : filtered ? "py-10" : "py-14"
      }`}
    >
      <div className={`relative mb-5 rounded-2xl border-2 border-b-4 border-border bg-muted p-3 shadow-[0_4px_0_0_hsl(var(--border))] ${compactOnPhone ? "hidden sm:block" : ""}`}>
        <img
          src="/mascot-car.png"
          alt="Art Garage"
          className={`${mascotSz} object-contain`}
        />
        {locked && (
          <span className="absolute -right-2 -top-2 flex h-8 w-8 items-center justify-center rounded-full border-2 border-border bg-muted text-primary-foreground shadow-[0_2px_0_0_hsl(var(--border))]">
            <Lock className="icon-md" />
          </span>
        )}
      </div>
      <h3 className="font-fredoka text-section font-bold text-foreground">{title}</h3>
      {description && (
        <p className="mt-1.5 max-w-sm font-nunito text-body text-muted-foreground">{description}</p>
      )}
      {children && (
        <div className="mt-5 flex flex-wrap items-center justify-center gap-3">{children}</div>
      )}
    </div>
  );
}
