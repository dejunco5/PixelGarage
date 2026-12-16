import { useState, useEffect, useCallback } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import { ArrowLeft, ChevronRight, Layers, Users, Car, Shapes, Tag, GitBranch } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { TYPE_ICONS } from "@/components/EncyclopediaCard";
import EncyclopediaMediaCarousel from "@/components/EncyclopediaMediaCarousel";
import SpottedInCommunity from "@/components/SpottedInCommunity";
import SimilarVehicles from "@/components/SimilarVehicles";
import { InfoTitle, InfoDetails, InfoDetail, InfoSection, CardTitle, CardDetails, CardDetail, TYPE_LINE_CLASS } from "@/components/InfoBlocks";

const VARIANT_GROUPS = [["fictional", "Fictional versions"], ["toy", "Toy versions"]];

// Real versions in one untitled list (API returns newest production first),
// then fictional and toy versions under their own headings.
function versionGroups(versions) {
  const groups = [{ key: "real", name: null, items: versions.filter((x) => !x.variant) }].filter((g) => g.items.length);
  for (const [variant, name] of VARIANT_GROUPS) {
    const items = versions.filter((x) => x.variant === variant);
    if (items.length) groups.push({ key: variant, name, items });
  }
  return groups;
}

function VersionThumb({ src, Icon }) {
  const [failed, setFailed] = useState(false);
  return (
    <div className="flex h-16 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl border-2 border-border bg-muted">
      {src && !failed ? (
        <img src={mediaUrl(src)} alt="" loading="lazy" className="h-full w-full object-cover" onError={() => setFailed(true)} />
      ) : (
        <Icon className="h-6 w-6 text-primary/70" />
      )}
    </div>
  );
}

// Row title: generation, else trim, else "Standard"; trim and production years as detail lines below.
function VersionRow({ v, backState, Icon }) {
  const title = v.generation || v.trim || "Standard";
  return (
    <Link
      to={`/encyclopedia/${encodeURIComponent(v.key)}`}
      state={backState}
      data-testid={`encyclopedia-version-${v.key}`}
      className="card-cozy flex items-center gap-3 p-4 transition-transform duration-150 hover:-translate-y-0.5"
    >
      <VersionThumb src={v.image} Icon={Icon} />
      <div className="min-w-0 flex-1">
        <CardTitle>{title}</CardTitle>
        {((v.trim && v.generation) || v.year_range) && (
          <div className="mt-1">
            <CardDetails>
              {v.trim && v.generation && <CardDetail icon={Tag}>{v.trim}</CardDetail>}
              {v.year_range && <CardDetail icon={GitBranch}>{v.year_range}</CardDetail>}
            </CardDetails>
          </div>
        )}
        {v.fun_fact && <p className="mt-1 line-clamp-2 font-nunito text-xs text-foreground/80">{v.fun_fact}</p>}
      </div>
      <ChevronRight className="h-5 w-5 shrink-0 text-muted-foreground" />
    </Link>
  );
}

export default function EncyclopediaModelPage() {
  const { modelKey } = useParams();
  const location = useLocation();
  const [model, setModel] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [loadError, setLoadError] = useState(false);

  const load = useCallback(async () => {
    setModel(null);
    setNotFound(false);
    setLoadError(false);
    try {
      const { data } = await api.get(`/encyclopedia/models/${encodeURIComponent(modelKey)}`);
      setModel(data);
    } catch (e) {
      if (e?.response?.status === 404) setNotFound(true);
      else setLoadError(true);
    }
  }, [modelKey]);

  useEffect(() => { load(); }, [load]);

  const TypeIcon = TYPE_ICONS[model?.vehicle_type] || Car;
  const backState = model && { from: `${location.pathname}${location.search}`, fromLabel: `${model.make} ${model.model}` };

  return (
    <div>
      <Link
        to="/feed?view=encyclopedia"
        data-testid="encyclopedia-model-back"
        className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-sm font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Back to Encyclopedia
      </Link>

      {notFound ? (
        <EmptyState testid="encyclopedia-model-not-found" title="Model not found" description="This model isn't in the encyclopedia yet." />
      ) : loadError ? (
        <LoadError testid="encyclopedia-model-load-error" what="this model" onRetry={load} />
      ) : model === null ? (
        <div className="space-y-4">
          <Skeleton className="h-48 w-full rounded-2xl" />
          <Skeleton className="h-8 w-1/2" />
        </div>
      ) : (
        <div data-testid="encyclopedia-model">
          <EncyclopediaMediaCarousel
            modelKey={modelKey}
            alt={`${model.make} ${model.model}`}
            Icon={TypeIcon}
          />
          <div className="mt-6">
            <InfoTitle testid="encyclopedia-model-title">{model.make} <span className="text-primary">{model.model}</span></InfoTitle>
            {model.vehicle_type && (
              <p data-testid="encyclopedia-model-type" className={`mt-1 flex items-center gap-1.5 ${TYPE_LINE_CLASS}`}>
                <Shapes className="h-3.5 w-3.5 text-primary" /> {model.vehicle_type}
              </p>
            )}
            {model.spotted_by > 0 && (
              <InfoDetails>
                <InfoDetail icon={Users} testid="encyclopedia-model-spotted">
                  Spotted by {model.spotted_by} {model.spotted_by === 1 ? "member" : "members"}
                </InfoDetail>
              </InfoDetails>
            )}
          </div>
          <InfoSection icon={Layers} title="Versions" testid="encyclopedia-versions-section">
            <div className="space-y-6">
              {versionGroups(model.versions).map((g) => (
                <section key={g.key} data-testid={`encyclopedia-versions-${g.key}`}>
                  {g.name && <h3 className="mb-2 font-fredoka text-base font-semibold text-foreground">{g.name}</h3>}
                  <div className="grid gap-3 sm:grid-cols-2">
                    {g.items.map((v) => <VersionRow key={v.key} v={v} backState={backState} Icon={TypeIcon} />)}
                  </div>
                </section>
              ))}
            </div>
          </InfoSection>
          <SpottedInCommunity make={model.make} model={model.model} seeAllTestid="encyclopedia-model-community" />
          <SimilarVehicles entryKey={model.versions?.[0]?.key} />
        </div>
      )}
    </div>
  );
}
