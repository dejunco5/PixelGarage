import { Loader2, Check, ScanSearch, Car, Palette } from "lucide-react";

// Real pipeline stages reported by the backend (GET /recognize/status).
const STEP_DEFS = {
  checking: { label: "Checking photo", Icon: ScanSearch },
  identifying: { label: "Identifying vehicle", Icon: Car },
  drawing_sprite: { label: "Drawing sprite", Icon: Palette },
};

export default function ProcessingOverlay({ stage = "checking", showSprite = true }) {
  // The sprite step only exists when a sprite was actually requested.
  const order = ["checking", "identifying", ...(showSprite ? ["drawing_sprite"] : [])];
  let activeIdx = order.indexOf(stage);
  if (activeIdx < 0) activeIdx = 0; // unknown/initial → first step
  const progress = Math.min(97, ((activeIdx + 0.5) / order.length) * 100);

  return (
    <section data-testid="processing-overlay">
      <div className="card-cozy relative overflow-hidden p-8">
        <div className="mb-6 flex items-center gap-3">
          <Car className="h-7 w-7 text-primary retro-bounce" strokeWidth={2.5} />
          <p className="font-vt323 text-3xl uppercase tracking-widest text-foreground">
            Working on it<span className="retro-dots text-primary" aria-hidden="true" />
          </p>
        </div>

        <ol className="flex flex-col gap-3">
          {order.map((key, i) => {
            const { label, Icon } = STEP_DEFS[key];
            const done = i < activeIdx;
            const active = i === activeIdx;
            const state = done ? "done" : active ? "active" : "pending";
            return (
              <li
                key={key}
                data-testid={`scan-step-${key}`}
                data-state={state}
                className={`flex items-center gap-3 font-vt323 text-xl uppercase tracking-wider ${
                  done ? "text-secondary" : active ? "text-foreground" : "text-muted-foreground/50"
                }`}
              >
                <span
                  className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border-2 ${
                    done
                      ? "border-secondary bg-secondary/15 text-secondary"
                      : active
                        ? "border-primary bg-primary/15 text-primary"
                        : "border-border text-muted-foreground/50"
                  }`}
                >
                  {done ? (
                    <Check className="h-5 w-5" />
                  ) : active ? (
                    <Loader2 className="h-5 w-5 animate-spin" />
                  ) : (
                    <Icon className="h-5 w-5" />
                  )}
                </span>
                {label}
              </li>
            );
          })}
        </ol>

        {/* Cozy retro progress bar along the bottom of the box */}
        <div data-testid="processing-progress" className="absolute inset-x-0 bottom-0 h-3 bg-muted">
          <div
            className="h-full rounded-r-full bg-primary transition-[width] duration-500 ease-out"
            style={{
              width: `${progress}%`,
              backgroundImage:
                "repeating-linear-gradient(45deg, transparent, transparent 8px, rgba(0,0,0,0.08) 8px, rgba(0,0,0,0.08) 16px)",
            }}
          />
        </div>
      </div>
      <p className="mt-4 font-nunito text-sm text-muted-foreground">
        This can take 10-25 seconds while we identify it{showSprite ? " and render your sprite" : ""}.
      </p>
    </section>
  );
}
