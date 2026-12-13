import { useState, useEffect, useCallback } from "react";
import { useParams, useSearchParams, useLocation, Link } from "react-router-dom";
import { ArrowLeft, ChevronRight, Layers } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { TYPE_ICONS } from "@/components/EncyclopediaCard";

// Consecutive versions sharing a generation (API returns newest production first).
function byGeneration(versions) {
  const groups = [];
  for (const v of versions) {
    const name = v.generation || "Other versions";
    const last = groups[groups.length - 1];
    if (last && last.name === name) last.items.push(v);
    else groups.push({ name, items: [v] });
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
  const [params] = useSearchParams();
  const toy = params.get("toy") === "1";
  const location = useLocation();
  const [model, setModel] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const [imageFailed, setImageFailed] = useState(false);

  const load = useCallback(async () => {
    setModel(null);
    setNotFound(false);
    setLoadError(false);
    try {
      const { data } = await api.get(`/encyclopedia/models/${encodeURIComponent(modelKey)}?toy=${toy}`);
      setModel(data);
    } catch (e) {
      if (e?.response?.status === 404) setNotFound(true);
      else setLoadError(true);
    }
  }, [modelKey, toy]);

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
          <div className="flex items-center justify-center rounded-2xl border-2 border-border bg-muted p-2">
            {model.image && !imageFailed ? (
              <img
                src={mediaUrl(model.image)}
                alt={`${model.make} ${model.model}`}
                className="max-h-[40vh] w-auto max-w-full rounded-xl object-contain"
                onError={() => setImageFailed(true)}
              />
            ) : (
              <div className="flex h-40 w-full items-center justify-center text-muted-foreground">
                <TypeIcon className="h-14 w-14" />
              </div>
            )}
          </div>
          <h1 className="mt-6 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
            {model.make} <span className="text-primary">{model.model}</span>
          </h1>
          <p data-testid="encyclopedia-model-count" className="mt-2 font-nunito text-sm text-muted-foreground">
            {model.versions.length} versions in the encyclopedia. Pick one to read more.
          </p>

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
