import { useState, useEffect, useCallback } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import { ArrowLeft, ChevronRight, Layers, Users } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { TYPE_ICONS } from "@/components/EncyclopediaCard";
import EncyclopediaMediaCarousel from "@/components/EncyclopediaMediaCarousel";

const VARIANT_GROUPS = [["fictional", "Fictional versions"], ["toy", "Toy versions"]];

// Real versions grouped by consecutive generation (API returns newest production first),
// then fictional and toy versions in their own groups.
function byGeneration(versions) {
  const groups = [];
  for (const v of versions.filter((x) => !x.variant)) {
    const name = v.generation || "Other versions";
    const last = groups[groups.length - 1];
    if (last && last.name === name) last.items.push(v);
    else groups.push({ name, items: [v] });
  }
  for (const [variant, name] of VARIANT_GROUPS) {
    const items = versions.filter((x) => x.variant === variant);
    if (items.length) groups.push({ name, items });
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

function VersionRow({ v, backState, Icon }) {
  return (
    <Link
      to={`/encyclopedia/${encodeURIComponent(v.key)}`}
      state={backState}
      data-testid={`encyclopedia-version-${v.key}`}
      className="card-cozy flex items-center gap-3 p-4 transition-transform duration-150 hover:-translate-y-0.5"
    >
      <VersionThumb src={v.image} Icon={Icon} />
      <div className="min-w-0 flex-1">
        <p className="font-fredoka text-base font-bold text-foreground">{v.trim || "Standard"}</p>
        {v.year_range && <p className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">{v.year_range}</p>}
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

  const TypeIcon = TYPE_ICONS[model?.vehicle_type] || Layers;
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
          <h1 className="mt-6 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
            {model.make} <span className="text-primary">{model.model}</span>
          </h1>
          <p data-testid="encyclopedia-model-count" className="mt-2 font-nunito text-sm text-muted-foreground">
            {model.versions.length} versions in the encyclopedia
            {model.spotted_by > 0 && <span data-testid="encyclopedia-model-spotted"> · Spotted by {model.spotted_by} {model.spotted_by === 1 ? "member" : "members"}</span>}
            . Pick one to read more.
          </p>
          <Link
              to={`/feed?q=${encodeURIComponent(`${model.make} ${model.model}`)}`}
              data-testid="encyclopedia-model-community"
              className="btn-pill-cozy mt-3 inline-flex gap-1.5 px-3 py-1.5 text-xs"
            >
              <Users className="h-3.5 w-3.5" /> See all in Community
            </Link>

          <div className="mt-6 space-y-6">
            {byGeneration(model.versions).map((g) => (
              <section key={g.name} data-testid={`encyclopedia-generation-${g.name}`}>
                <h2 className="mb-2 font-fredoka text-lg font-semibold text-foreground">{g.name}</h2>
                <div className="grid gap-3 sm:grid-cols-2">
                  {g.items.map((v) => <VersionRow key={v.key} v={v} backState={backState} Icon={TypeIcon} />)}
                </div>
              </section>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
