import { useState, useEffect, useCallback } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import {
  ArrowLeft, BookOpen,
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers, Zap, Forklift, Mountain, ToyBrick,
  Rocket,
} from "lucide-react";
import api from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import EncyclopediaMediaCarousel from "@/components/EncyclopediaMediaCarousel";
import KindPills from "@/components/KindPills";
import SpottedInCommunity from "@/components/SpottedInCommunity";
import SimilarVehicles from "@/components/SimilarVehicles";

const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Aircraft: Plane, Airplane: Plane, Helicopter: Plane, Train: TrainFront, Spacecraft: Rocket, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Diecast: ToyBrick, Other: Layers,
};

const slug = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-");

function Spec({ label, value, estimated }) {
  return (
    <div className="card-cozy p-3">
      <p className="font-vt323 text-[14px] uppercase tracking-wider text-primary">{label}</p>
      <p className="mt-1 font-fredoka text-sm font-semibold text-foreground">
        {value}
        {estimated && <span data-testid={`spec-estimated-${slug(label)}`} className="ml-1.5 font-nunito text-[11px] font-normal text-muted-foreground">estimated</span>}
      </p>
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

  const load = useCallback(async () => {
    setEntry(null);
    setNotFound(false);
    setLoadError(false);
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
          <EncyclopediaMediaCarousel
            modelKey={entry.make_model_key || `${entry.make}|${entry.model}`.toLowerCase()}
            version={entry.key}
            alt={`${entry.make} ${entry.model}`}
            Icon={TypeIcon}
          />

          <h1 className="mt-6 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
            {entry.make} <span className="text-primary">{entry.model}</span>
          </h1>

          <KindPills item={{ is_toy: entry.variant === "toy", is_fictional: entry.variant === "fictional" || !!entry.is_fictional }} testid="encyclopedia-detail-kind" className="mr-2 mt-2" />
          {(entry.generation || entry.trim || entry.year_range) && (
            <span className="mt-2 inline-block rounded-full border-2 border-border bg-card px-3 py-1 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
              {[entry.generation, entry.trim, entry.year_range].filter(Boolean).join(" · ")}
            </span>
          )}
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <div className="order-last basis-full">
              <SpottedInCommunity make={entry.make} model={entry.model} yearRange={entry.year_range || ""} seeAllTestid="encyclopedia-detail-community" />
              <SimilarVehicles entryKey={entry.key} />
            </div>
            {entry.spotted_by > 0 && (
              <span data-testid="encyclopedia-detail-spotted" className="font-nunito text-sm text-muted-foreground">
                Spotted by {entry.spotted_by} {entry.spotted_by === 1 ? "member" : "members"}
              </span>
            )}
          </div>

          {entry.summary && (
            <p className="mt-6 font-nunito text-base leading-relaxed text-foreground">{entry.summary}</p>
          )}

          {entry.specs?.length > 0 && (
            <div data-testid="encyclopedia-specs" className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3">
              {entry.specs.map((s) => (
                <Spec key={s.label} label={s.label} value={s.value} estimated={s.estimated === true} />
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
