import { useState, useEffect } from "react";
import { Loader2, Check, X, ScanSearch, Car, Palette } from "lucide-react";

// Real pipeline stages reported by the backend (GET /recognize/status).
const STEP_DEFS = {
  checking: { label: "Checking photo", Icon: ScanSearch },
  identifying: { label: "Identifying vehicle", Icon: Car },
  drawing_sprite: { label: "Drawing artwork", Icon: Palette },
};

export default function ProcessingOverlay({ stage = "checking", showSprite = true, failed = false, errorMsg, onRetry }) {
  // Count up so a long step (e.g. a slow "Identifying") feels transparent.
  // Freeze the timer once the scan has failed.
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (failed) return;
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(t);
  }, [failed]);

  // The sprite step only exists when a sprite was actually requested.
  const order = ["checking", "identifying", ...(showSprite ? ["drawing_sprite"] : [])];
  let activeIdx = order.indexOf(stage);
  if (activeIdx < 0) activeIdx = 0; // unknown/initial → first step
  const progress = Math.min(97, ((activeIdx + 0.5) / order.length) * 100);

  return (
    <section data-testid="processing-overlay">
      <div className="card-cozy relative overflow-hidden p-8">
        <div className="mb-6 flex items-center gap-3">
          <Car
            className={`h-7 w-7 ${failed ? "text-destructive" : "text-primary retro-bounce"}`}
            strokeWidth={2.5}
          />
          <p className="font-vt323 text-2xl uppercase tracking-widest text-foreground">
            {failed ? (
              "Scan stopped"
            ) : (
              <>Working on it<span className="retro-dots text-primary" aria-hidden="true" /></>
            )}
          </p>
        </div>

        <ol className="flex flex-col gap-3">
          {order.map((key, i) => {
            const { label, Icon } = STEP_DEFS[key];
            const done = i < activeIdx;
            const active = i === activeIdx;
            const isFailed = active && failed;
            const state = done ? "done" : isFailed ? "failed" : active ? "active" : "pending";
            return (
              <li
                key={key}
                data-testid={`scan-step-${key}`}
                data-state={state}
                className={`flex items-center gap-3 font-vt323 text-base uppercase tracking-wider ${
                  isFailed
                    ? "text-destructive"
                    : done
                      ? "text-secondary"
                      : active
                        ? "text-foreground"
                        : "text-muted-foreground/50"
                }`}
              >
                <span
                  className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border-2 ${
                    isFailed
                      ? "border-destructive bg-destructive/15 text-destructive"
                      : done
                        ? "border-secondary bg-secondary/15 text-secondary"
                        : active
                          ? "border-primary bg-primary/15 text-primary"
                          : "border-border text-muted-foreground/50"
                  }`}
                >
                  {isFailed ? (
                    <X className="h-5 w-5" />
                  ) : done ? (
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

        {!failed && (
          <div className="mt-5 flex flex-col gap-1">
            <p
              data-testid="scan-elapsed"
              className="font-vt323 text-[14px] uppercase tracking-wider text-muted-foreground"
            >
              {elapsed}s elapsed
            </p>
            {elapsed >= 20 && (
              <p data-testid="scan-slow-hint" className="font-nunito text-sm text-muted-foreground">
                Gemini is busy, hang tight — good scans are worth the wait.
              </p>
            )}
          </div>
        )}

        {/* Cozy retro progress bar along the bottom of the box */}
        <div data-testid="processing-progress" className="absolute inset-x-0 bottom-0 h-3 bg-muted">
          <div
            className={`h-full rounded-r-full transition-[width] duration-500 ease-out ${failed ? "bg-destructive" : "bg-primary"}`}
            style={{
              width: `${progress}%`,
              backgroundImage:
                "repeating-linear-gradient(45deg, transparent, transparent 8px, rgba(0,0,0,0.08) 8px, rgba(0,0,0,0.08) 16px)",
            }}
          />
        </div>
      </div>

      {failed ? (
        <div className="mt-4 flex flex-col items-start gap-3">
          <p data-testid="scan-error-msg" className="font-nunito text-sm text-destructive">
            {errorMsg || "Something went wrong during the scan."}
          </p>
          {onRetry && (
            <button
              data-testid="scan-retry-btn"
              onClick={onRetry}
              className="btn-primary-cozy px-5 py-2.5 text-sm"
            >
              Try again
            </button>
          )}
        </div>
      ) : (
        <p className="mt-4 font-nunito text-sm text-muted-foreground">
          This can take 10-25 seconds while we identify it{showSprite ? " and render your artwork" : ""}.
        </p>
      )}
    </section>
  );
}
