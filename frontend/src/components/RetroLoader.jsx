import { Car } from "lucide-react";

// Cozy-retro loading indicator: a bouncing pixel car + blinking "LOADING".
// Drop-in replacement for the old spinner (renders inside existing centered
// containers). Respects reduce-motion via CSS (bounce/blink disabled there).
export default function RetroLoader({ label = "Loading", size = "md", testid }) {
  const carSz = size === "sm" ? "icon-md" : "icon-art";
  const barW = size === "sm" ? "w-16" : size === "lg" ? "w-40" : "w-28";
  const textSz = size === "sm" ? "text-body" : "text-sub";

  return (
    <div
      data-testid={testid || "retro-loader"}
      className="flex flex-col items-center justify-center gap-2"
      role="status"
      aria-live="polite"
    >
      <Car className={`${carSz} text-foreground retro-bounce`} />
      <div className={`overflow-hidden rounded-full border-2 border-border bg-muted ${barW} h-2`}>
        <div className="retro-loader-bar h-full w-1/2 rounded-full bg-muted" />
      </div>
      <span className={`font-data text-muted-foreground ${textSz}`}>
        {label}
        <span className="retro-dots" aria-hidden="true" />
      </span>
    </div>
  );
}
