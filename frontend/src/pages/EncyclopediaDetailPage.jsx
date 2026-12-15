import { useState, useEffect, useCallback } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import { ArrowLeft, BookOpen, Car, CalendarRange, GitBranch, Tag, Shapes, Users, Info, Gauge } from "lucide-react";
import api from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import EncyclopediaMediaCarousel from "@/components/EncyclopediaMediaCarousel";
import KindPills from "@/components/KindPills";
import SpottedInCommunity from "@/components/SpottedInCommunity";
import SimilarVehicles from "@/components/SimilarVehicles";
import { TYPE_ICONS } from "@/components/EncyclopediaCard";
import { InfoTitle, InfoDetails, InfoDetail, InfoPills, InfoSection, InfoSpec, TYPE_LINE_CLASS } from "@/components/InfoBlocks";
import { bodyLabel } from "@/lib/bodyFilter";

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

          {/* Title block: title → type line → details lines → pills (as on the info pages) */}
          <div className="mt-6">
            <InfoTitle testid="encyclopedia-detail-title">{entry.make} <span className="text-primary">{entry.model}</span></InfoTitle>
            {entry.vehicle_type && (
              <p data-testid="encyclopedia-detail-type" className={`mt-1 flex items-center gap-1.5 ${TYPE_LINE_CLASS}`}>
                <TypeIcon className="h-3.5 w-3.5 text-primary" /> {entry.vehicle_type}
              </p>
            )}
            <InfoDetails>
              {entry.year_range && <InfoDetail icon={CalendarRange} testid="encyclopedia-detail-years">{entry.year_range}</InfoDetail>}
              {entry.generation && <InfoDetail icon={GitBranch} testid="encyclopedia-detail-generation">{entry.generation}</InfoDetail>}
              {entry.trim && <InfoDetail icon={Tag} testid="encyclopedia-detail-trim">{entry.trim}</InfoDetail>}
              {entry.body_style && <InfoDetail icon={Shapes} testid="encyclopedia-detail-body">{bodyLabel(entry.body_style)}</InfoDetail>}
              {entry.spotted_by > 0 && (
                <InfoDetail icon={Users} testid="encyclopedia-detail-spotted">
                  Spotted by {entry.spotted_by} {entry.spotted_by === 1 ? "member" : "members"}
                </InfoDetail>
              )}
            </InfoDetails>
            {(entry.variant === "toy" || entry.variant === "fictional" || entry.is_fictional) && (
              <InfoPills>
                <KindPills item={{ is_toy: entry.variant === "toy", is_fictional: entry.variant === "fictional" || !!entry.is_fictional }} testid="encyclopedia-detail-kind" />
              </InfoPills>
            )}
          </div>

          {entry.summary && (
            <InfoSection icon={Info} title="About" testid="encyclopedia-about-section">
              <p className="font-nunito text-base leading-relaxed text-foreground">{entry.summary}</p>
            </InfoSection>
          )}

          {entry.specs?.length > 0 && (
            <InfoSection icon={Gauge} title="Specs" testid="encyclopedia-specs-section">
              <div data-testid="encyclopedia-specs" className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                {entry.specs.map((s) => (
                  <InfoSpec key={s.label} label={s.label} value={s.value} estimated={s.estimated === true} />
                ))}
              </div>
            </InfoSection>
          )}

          {entry.fun_facts?.length > 0 && (
            <InfoSection icon={BookOpen} title="Garage Lore" testid="encyclopedia-lore-section">
              <div data-testid="encyclopedia-lore" className="flex flex-col gap-3">
                {entry.fun_facts.map((f, i) => (
                  <div key={f} className="card-cozy flex gap-3 p-4">
                    <span className="font-vt323 text-2xl leading-none text-primary">{i + 1}</span>
                    <p className="font-nunito text-sm leading-relaxed text-foreground">{f}</p>
                  </div>
                ))}
              </div>
            </InfoSection>
          )}

          <SpottedInCommunity make={entry.make} model={entry.model} yearRange={entry.year_range || ""} seeAllTestid="encyclopedia-detail-community" />
          <SimilarVehicles entryKey={entry.key} />
        </div>
      )}
    </div>
  );
}
