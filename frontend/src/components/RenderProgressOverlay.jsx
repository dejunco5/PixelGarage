import { useState, useEffect } from "react";
import { Loader2, Check, X, Sparkles, Image as ImageIcon, Palette, Brush, Wand2 } from "lucide-react";

// Render pipeline stages reported by the backend on the car record (sprite_stage).
// Steps are shown/hidden based on the user's selections (reference style / scene).
const STEP_DEFS = {
  preparing: { label: "Preparing", Icon: Wand2 },
  reading_style: { label: "Reading your reference style", Icon: ImageIcon },
  reading_scene: { label: "Reading the reference scene", Icon: Sparkles },
  painting: { label: "Rendering your artwork", Icon: Brush },
  finishing: { label: "Finishing touches", Icon: Palette },
};

// Mirrors ProcessingOverlay (the scan screen). `steps` is the ordered list of
// stage keys that apply to this render; `stage` is the current backend stage.
export default function RenderProgressOverlay({ steps, stage = "preparing", failed = false, errorMsg, onRetry, onCancel, cancelling = false }) {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (failed) return;
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(t);
  }, [failed]);

  const order = (steps && steps.length ? steps : ["preparing", "painting", "finishing"]).filter((k) => STEP_DEFS[k]);
  let activeIdx = order.indexOf(stage);
  if (activeIdx < 0) activeIdx = 0;
  const progress = Math.min(97, ((activeIdx + 0.5) / order.length) * 100);

  return (
    <section data-testid="render-progress-overlay">
      <div className="card-cozy relative overflow-hidden p-8">
        <div className="mb-6 flex items-center gap-3">
          <Palette
            className={`h-7 w-7 ${failed ? "text-destructive" : "text-primary retro-bounce"}`}
            strokeWidth={2.5}
          />
          <p className="font-vt323 text-2xl uppercase tracking-widest text-foreground">
            {failed ? (
              "Render stopped"
            ) : (
              <>Making your art<span className="retro-dots text-primary" aria-hidden="true" /></>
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
                data-testid={`render-step-${key}`}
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
              data-testid="render-elapsed"
              className="font-vt323 text-[14px] uppercase tracking-wider text-muted-foreground"
            >
              {elapsed}s elapsed
            </p>
            {elapsed >= 20 && (
              <p data-testid="render-slow-hint" className="font-nunito text-sm text-muted-foreground">
                Gemini is busy, hang tight — good art is worth the wait.
              </p>
            )}
          </div>
        )}

        <div data-testid="render-progress-bar" className="absolute inset-x-0 bottom-0 h-3 bg-muted">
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

      {!failed && onCancel && (
        <div className="mt-4 flex justify-center">
          <button
            type="button"
            data-testid="render-cancel-btn"
            onClick={onCancel}
            disabled={cancelling}
            className="flex items-center gap-2 rounded-full border-2 border-border px-5 py-2 font-fredoka text-sm font-semibold text-muted-foreground transition-colors hover:border-destructive hover:text-destructive disabled:opacity-60"
          >
            {cancelling ? <Loader2 className="h-4 w-4 animate-spin" /> : <X className="h-4 w-4" />}
            {cancelling ? "Cancelling…" : "Cancel render"}
          </button>
        </div>
      )}

      {failed && (
        <div className="mt-4 flex flex-col items-start gap-3">
          <p data-testid="render-error-msg" className="font-nunito text-sm text-destructive">
            {errorMsg || "Something went wrong while rendering."}
          </p>
          {onRetry && (
            <button
              data-testid="render-retry-btn"
              onClick={onRetry}
              className="btn-primary-cozy px-5 py-2.5 text-sm"
            >
              Try again
            </button>
          )}
        </div>
      )}
    </section>
  );
}
