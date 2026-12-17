import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { List, Map as MapIcon, Stamp } from "lucide-react";
import api from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import { SectionHeading } from "@/components/SectionHeading";
import { CompactCard, COMPACT_GRID_CLASS, CardDetail } from "@/components/InfoBlocks";
import { LandmarkImage } from "@/components/LandmarkMedia";
import { PassportStamp } from "@/components/PassportStamp";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";
import { categoryOf, placeLine, LANDMARK_CATEGORIES } from "@/lib/landmarks";

const shortDate = (iso) => new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
const plural = (n, one, many) => `${n.toLocaleString()} ${n === 1 ? one : many}`;

function Switch({ value, onChange, options, testid }) {
  return (
    <div role="tablist" data-testid={testid} className="inline-flex items-center gap-1 rounded-2xl border-2 border-border bg-card p-1">
      {options.map((o) => (
        <button key={o.id} type="button" role="tab" aria-selected={value === o.id} data-testid={`${testid}-${o.id}`}
          onClick={() => onChange(o.id)} className={`pill-cozy${value === o.id ? " is-on" : ""}`}>
          {o.Icon && <o.Icon className="icon-sm" />} {o.label}
        </button>
      ))}
    </div>
  );
}

function PassportList({ stamps, onOpen }) {
  return (
    <div data-testid="passport-list" className={COMPACT_GRID_CLASS}>
      {stamps.map((s) => (
        <CompactCard key={s.landmark_id} testid={`passport-list-item-${s.landmark_id}`} onClick={() => onOpen(s.landmark_id)}
          thumb={<LandmarkImage lm={{ category: s.category, thumb: s.thumb }} />} title={s.name}>
          <CardDetail icon={categoryOf(s.category).Icon}>{shortDate(s.checked_in_at)}</CardDetail>
          {placeLine(s) && <CardDetail sub>{placeLine(s)}</CardDetail>}
        </CompactCard>
      ))}
    </div>
  );
}

function PassportPages({ stamps, group, onOpen }) {
  const pages = useMemo(() => {
    const by = {};
    for (const s of stamps) {
      const key = group === "country" ? s.country || "Somewhere" : s.category;
      (by[key] = by[key] || []).push(s);
    }
    const order = group === "category" ? LANDMARK_CATEGORIES.map((c) => c.id) : Object.keys(by).sort((a, b) => a.localeCompare(b));
    return order.filter((k) => by[k]).map((k) => ({ key: k, title: group === "category" ? categoryOf(k).label : k, stamps: by[k] }));
  }, [stamps, group]);
  return (
    <div data-testid="passport-pages" className="grid gap-6 lg:grid-cols-2">
      {pages.map((p) => (
        <section key={p.key} data-testid={`passport-page-${p.key}`} className="card-cozy p-5">
          <SectionHeading as="h3" Icon={Stamp} count={p.stamps.length} className="mb-4">{p.title}</SectionHeading>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
            {p.stamps.map((s) => (
              <button key={s.landmark_id} type="button" onClick={() => onOpen(s.landmark_id)} className="tap-surface rounded-2xl p-1">
                <PassportStamp stamp={s} testid={`passport-stamp-${s.landmark_id}`} />
              </button>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

// Garage → Landmarks: the member's checked-in landmarks as a List or as Passport pages (Phase 27 adds rewards).
export default function GarageLandmarks() {
  const navigate = useNavigate();
  const { openLandmark } = useLandmarkDrawer();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const [mode, setMode] = useState("list");
  const [group, setGroup] = useState("country");
  const [reload, setReload] = useState(0);
  useEffect(() => {
    api.get("/landmarks/passport").then(({ data: d }) => setData(d)).catch(() => setError(true));
  }, [reload]);
  const open = (id) => openLandmark(id, { onChanged: () => setReload((n) => n + 1) });

  if (error) return <LoadError testid="passport-load-error" what="your passport" onRetry={() => { setError(false); setReload((n) => n + 1); }} />;
  if (!data) return <SkeletonFeedGrid count={6} />;
  const t = data.totals;
  return (
    <div data-testid="garage-landmarks">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Switch value={mode} onChange={setMode} testid="garage-landmarks-mode"
          options={[{ id: "list", label: "List", Icon: List }, { id: "passport", label: "Passport", Icon: Stamp }]} />
        {mode === "passport" && t.stamps > 0 && (
          <Switch value={group} onChange={setGroup} testid="passport-group"
            options={[{ id: "country", label: "By country" }, { id: "category", label: "By category" }]} />
        )}
      </div>
      {t.stamps === 0 ? (
        <EmptyState testid="passport-empty" title="Your passport is empty" description="Find a landmark on the map and check in when you're there to get your first stamp.">
          <button type="button" data-testid="passport-empty-map" onClick={() => navigate("/map")} className="btn-primary-cozy btn-md">
            <MapIcon className="icon-md" /> Find a landmark
          </button>
        </EmptyState>
      ) : (
        <>
          <p data-testid="passport-header" className="mb-4 font-data text-body text-muted-foreground">
            {mode === "passport"
              ? `${plural(t.stamps, "stamp", "stamps")} · ${plural(t.countries, "country", "countries")} · ${plural(t.continents, "continent", "continents")}`
              : `${plural(t.stamps, "landmark", "landmarks")} in your passport`}
          </p>
          {mode === "passport" ? <PassportPages stamps={data.stamps} group={group} onOpen={open} /> : <PassportList stamps={data.stamps} onOpen={open} />}
        </>
      )}
    </div>
  );
}
