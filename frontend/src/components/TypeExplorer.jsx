import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, ScanLine, ArrowRight, Check } from "lucide-react";
import api from "@/lib/api";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { VEHICLE_TYPES, VEHICLE_TYPE_COUNT, caughtTypeCount, nextThreshold } from "@/lib/vehicleTypes";

// A checklist-style grid of all recognized vehicle types. Caught types are lit
// with their count; missing ones are greyed. Tapping a tile opens a short
// spotlight with the type's blurb, badge progress, and your catches.
export default function TypeExplorer({ counts = {}, onViewAll }) {
  const navigate = useNavigate();
  const [openType, setOpenType] = useState(null);
  const [spotVehicles, setSpotVehicles] = useState(null);

  const caught = caughtTypeCount(counts);

  useEffect(() => {
    if (!openType) return;
    setSpotVehicles(null);
    let cancelled = false;
    api
      .get(`/garage?type=${encodeURIComponent(openType.id)}&limit=12`)
      .then(({ data }) => !cancelled && setSpotVehicles(data || []))
      .catch(() => !cancelled && setSpotVehicles([]));
    return () => {
      cancelled = true;
    };
  }, [openType]);

  const active = openType;
  const activeCount = active ? counts[active.id] || 0 : 0;
  const next = active ? nextThreshold(active.id, activeCount) : null;

  return (
    <div data-testid="type-explorer">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <p className="font-nunito text-sm text-muted-foreground">
          Every kind of ride PixelGarage recognizes. Tap a type to see your catches and what's
          left to hunt down.
        </p>
        <span
          data-testid="types-caught-summary"
          className="shrink-0 rounded-full border-2 border-primary/50 bg-primary/10 px-3 py-1 font-fredoka text-sm font-bold text-primary"
        >
          {caught}/{VEHICLE_TYPE_COUNT} types caught
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {VEHICLE_TYPES.map((t) => {
          const c = counts[t.id] || 0;
          const has = c > 0;
          return (
            <button
              key={t.id}
              data-testid={`type-tile-${t.id}`}
              data-caught={has ? "true" : "false"}
              onClick={() => setOpenType(t)}
              className={`card-cozy relative flex flex-col items-center gap-2 p-4 text-center transition-transform duration-150 hover:-translate-y-1 ${
                has ? "" : "opacity-55 grayscale"
              }`}
            >
              {has && (
                <span
                  data-testid={`type-tile-count-${t.id}`}
                  className="absolute right-2 top-2 flex h-6 min-w-6 items-center justify-center rounded-full bg-primary px-1.5 font-fredoka text-xs font-bold text-primary-foreground"
                >
                  {c}
                </span>
              )}
              <span
                className={`flex h-12 w-12 items-center justify-center rounded-2xl ${
                  has ? "bg-primary/15 text-primary" : "bg-muted text-muted-foreground"
                }`}
              >
                <t.Icon className="h-6 w-6" />
              </span>
              <span className="font-fredoka text-sm font-semibold text-foreground">{t.label}</span>
              <span className="font-vt323 text-xs uppercase tracking-wider text-muted-foreground">
                {has ? `${c} caught` : "not caught"}
              </span>
            </button>
          );
        })}
      </div>

      <Dialog open={!!openType} onOpenChange={(o) => !o && setOpenType(null)}>
        <DialogContent data-testid="type-spotlight" className="max-w-md">
          {active && (
            <>
              <div className="flex items-center gap-3">
                <span
                  className={`flex h-12 w-12 items-center justify-center rounded-2xl ${
                    activeCount > 0 ? "bg-primary/15 text-primary" : "bg-muted text-muted-foreground"
                  }`}
                >
                  <active.Icon className="h-6 w-6" />
                </span>
                <div>
                  <DialogTitle className="font-fredoka text-2xl font-bold text-foreground">
                    {active.label}
                  </DialogTitle>
                  <DialogDescription className="font-nunito text-sm text-muted-foreground">
                    {active.blurb}
                  </DialogDescription>
                </div>
              </div>

              <div
                data-testid="type-spotlight-progress"
                className="mt-2 rounded-xl border-2 border-border bg-card p-3"
              >
                <p className="font-fredoka text-sm font-semibold text-foreground">
                  You've caught{" "}
                  <span className="text-primary">
                    {activeCount} {active.label.toLowerCase()}
                    {activeCount === 1 ? "" : "s"}
                  </span>
                  .
                </p>
                <p className="mt-1 flex items-center gap-1.5 font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
                  {next != null ? (
                    <>
                      <ArrowRight className="h-3.5 w-3.5 text-secondary" />
                      {next - activeCount} more for the next {active.label} badge
                    </>
                  ) : (
                    <>
                      <Check className="h-3.5 w-3.5 text-primary" />
                      All {active.label} badges unlocked!
                    </>
                  )}
                </p>
              </div>

              {spotVehicles === null ? (
                <div className="flex justify-center py-8">
                  <Loader2 className="h-6 w-6 animate-spin text-primary" />
                </div>
              ) : spotVehicles.length > 0 ? (
                <>
                  <div
                    data-testid="type-spotlight-grid"
                    className="mt-1 grid grid-cols-3 gap-2 sm:grid-cols-4"
                  >
                    {spotVehicles.map((v) => (
                      <div
                        key={v.id}
                        title={`${v.make} ${v.model}`}
                        className="flex flex-col items-center gap-1 rounded-xl border-2 border-border bg-card p-2"
                      >
                        <img
                          src={v.sprite_image || v.original_image}
                          alt={`${v.make} ${v.model}`}
                          className="h-12 w-full object-contain"
                        />
                        <span className="line-clamp-1 w-full text-center font-fredoka text-[10px] font-semibold text-foreground">
                          {v.model}
                        </span>
                      </div>
                    ))}
                  </div>
                  {onViewAll && (
                    <button
                      data-testid="type-spotlight-view-all"
                      onClick={() => {
                        setOpenType(null);
                        onViewAll(active.id);
                      }}
                      className="btn-ghost-cozy mt-2 flex w-full items-center justify-center gap-2 px-4 py-2.5 text-sm"
                    >
                      View all {active.label} in garage <ArrowRight className="h-4 w-4" />
                    </button>
                  )}
                </>
              ) : (
                <div
                  data-testid="type-spotlight-empty"
                  className="mt-1 flex flex-col items-center gap-3 rounded-xl border-2 border-dashed border-border p-6 text-center"
                >
                  <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
                    <ScanLine className="h-6 w-6" />
                  </span>
                  <p className="font-nunito text-sm text-muted-foreground">
                    You haven't caught a {active.label.toLowerCase()} yet. Go spot one in the wild!
                  </p>
                  <button
                    data-testid="type-spotlight-scan"
                    onClick={() => navigate("/scan")}
                    className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5 text-sm"
                  >
                    <ScanLine className="h-4 w-4" /> Scan a {active.label.toLowerCase()}
                  </button>
                </div>
              )}
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
