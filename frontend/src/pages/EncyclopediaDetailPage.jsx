import { useState, useEffect, useCallback } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import {
  ArrowLeft, BookOpen,
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers, Zap, Forklift, Mountain, ToyBrick,
} from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";

const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Airplane: Plane, Helicopter: Plane, Train: TrainFront, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Diecast: ToyBrick, Other: Layers,
};

function Spec({ label, value }) {
  return (
    <div className="card-cozy p-3">
      <p className="font-vt323 text-[14px] uppercase tracking-wider text-primary">{label}</p>
      <p className="mt-1 font-fredoka text-sm font-semibold text-foreground">{value}</p>
    </div>
  );
}

export default function EncyclopediaDetailPage() {
  const { key } = useParams();
  const location = useLocation();
  const backTo = location.state?.from || "/feed?view=encyclopedia";

  const [entry, setEntry] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const [imageFailed, setImageFailed] = useState(false);

  const load = useCallback(async () => {
    setEntry(null);
    setNotFound(false);
    setLoadError(false);
    setImageFailed(false);
    try {
      const { data } = await api.get(`/encyclopedia/${encodeURIComponent(key)}`);
      setEntry(data);
    } catch (e) {
      if (e?.response?.status === 404) setNotFound(true);
      else setLoadError(true);
    }
  }, [key]);

  useEffect(() => { load(); }, [load]);

  const TypeIcon = entry ? (TYPE_ICONS[entry.vehicle_type] || Car) : Car;
  const showImage = entry?.image && !imageFailed;

  return (
    <div>
      <Link
        to={backTo}
        className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-sm font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Back to {location.state?.fromLabel || "Encyclopedia"}
      </Link>

      {notFound ? (
        <EmptyState testid="encyclopedia-detail-not-found" title="Entry not found" description="This encyclopedia entry doesn't exist." />
      ) : loadError ? (
        <LoadError testid="encyclopedia-detail-load-error" what="this entry" onRetry={load} />
      ) : entry === null ? (
        <div data-testid="encyclopedia-detail-loading" className="space-y-4">
          <Skeleton className="h-64 w-full rounded-2xl" />
          <Skeleton className="h-8 w-1/2" />
          <Skeleton className="h-4 w-1/3" />
        </div>
      ) : (
        <div data-testid="encyclopedia-detail">
          <div className="relative flex items-center justify-center rounded-2xl border-2 border-border bg-muted p-2">
            {showImage ? (
              <img
                src={mediaUrl(entry.image)}
                alt={`${entry.make} ${entry.model}`}
                className="max-h-[62vh] w-auto max-w-full rounded-xl object-contain"
                onError={() => setImageFailed(true)}
              />
            ) : (
              <div className="flex h-64 w-full items-center justify-center text-muted-foreground">
                <TypeIcon className="h-16 w-16" />
              </div>
            )}
          </div>

          <h1 className="mt-6 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
            {entry.make} <span className="text-primary">{entry.model}</span>
          </h1>

          {(entry.generation || entry.trim || entry.year_range) && (
            <span className="mt-2 inline-block rounded-full border-2 border-border bg-card px-3 py-1 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
              {[entry.generation, entry.trim, entry.year_range].filter(Boolean).join(" · ")}
            </span>
          )}

          {entry.summary && (
            <p className="mt-6 font-nunito text-base leading-relaxed text-foreground">{entry.summary}</p>
          )}

          {entry.specs?.length > 0 && (
            <div data-testid="encyclopedia-specs" className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3">
              {entry.specs.map((s) => (
                <Spec key={s.label} label={s.label} value={s.value} />
              ))}
            </div>
          )}

          {entry.fun_facts?.length > 0 && (
            <div className="mt-10">
              <div className="mb-4 flex items-center gap-2">
                <BookOpen className="h-5 w-5 text-primary" />
                <h2 className="font-fredoka text-2xl font-bold text-foreground">Garage Lore</h2>
              </div>
              <div data-testid="encyclopedia-lore" className="flex flex-col gap-3">
                {entry.fun_facts.map((f, i) => (
                  <div key={f} className="card-cozy flex gap-3 p-4">
                    <span className="font-vt323 text-2xl leading-none text-primary">{i + 1}</span>
                    <p className="font-nunito text-sm leading-relaxed text-foreground">{f}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
