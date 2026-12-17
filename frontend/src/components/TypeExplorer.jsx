import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { ScanLine, ArrowRight, Check } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { SkeletonFeedGrid } from "@/components/Skeleton";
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
        <p className="font-nunito text-body text-muted-foreground">
          Every kind of ride Art Garage recognizes. Tap a type to see your spots and what's
          left to hunt down.
        </p>
        <span
          data-testid="types-caught-summary"
          className="shrink-0 rounded-full border-2 border-border bg-muted px-3 py-1 font-fredoka text-body font-bold text-foreground"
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
                  className="absolute right-2 top-2 flex h-6 min-w-6 items-center justify-center rounded-full bg-primary px-1.5 font-fredoka text-detail font-bold text-primary-foreground"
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
              <span className="font-fredoka text-body font-semibold text-foreground">{t.label}</span>
              <span className="font-data text-fine text-muted-foreground">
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
                  <DialogTitle className="font-fredoka text-section font-bold text-foreground">
                    {active.label}
                  </DialogTitle>
                  <DialogDescription className="font-nunito text-body text-muted-foreground">
                    {active.blurb}
                  </DialogDescription>
                </div>
              </div>

              <div
                data-testid="type-spotlight-progress"
                className="mt-2 rounded-xl border-2 border-border bg-card p-3"
              >
                <p className="font-fredoka text-body font-semibold text-foreground">
                  You've caught{" "}
                  <span className="text-foreground">
                    {activeCount} {active.label.toLowerCase()}
                    {activeCount === 1 ? "" : "s"}
                  </span>
                  .
                </p>
                <p className="mt-1 flex items-center gap-1.5 font-data text-body text-muted-foreground">
                  {next != null ? (
                    <>
                      <ArrowRight className="icon-sm text-muted-foreground" />
                      {next - activeCount} more for the next {active.label} badge
                    </>
                  ) : (
                    <>
                      <Check className="icon-sm text-muted-foreground" />
                      All {active.label} badges unlocked!
                    </>
                  )}
                </p>
              </div>

              {spotVehicles === null ? (
                <SkeletonFeedGrid count={3} />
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
                          src={mediaUrl(v.sprite_image || v.original_image)}
                          alt={`${v.make} ${v.model}`}
                          className="h-12 w-full object-contain"
                        />
                        <span className="line-clamp-1 w-full text-center font-fredoka text-fine font-semibold text-foreground">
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
                      className="btn-ghost-cozy btn-md mt-2 w-full"
                    >
                      View all {active.label} in garage <ArrowRight className="icon-md" />
                    </button>
                  )}
                </>
              ) : (
                <div
                  data-testid="type-spotlight-empty"
                  className="mt-1 flex flex-col items-center gap-3 rounded-xl border-2 border-dashed border-border p-6 text-center"
                >
                  <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-muted text-foreground">
                    <ScanLine className="icon-xl" />
                  </span>
                  <p className="font-nunito text-body text-muted-foreground">
                    You haven't caught a {active.label.toLowerCase()} yet. Go spot one in the wild!
                  </p>
                  <button
                    data-testid="type-spotlight-scan"
                    onClick={() => navigate("/capture")}
                    className="btn-primary-cozy btn-md"
                  >
                    <ScanLine className="icon-md" /> Capture a {active.label.toLowerCase()}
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
