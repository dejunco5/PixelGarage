import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Eye, Landmark, List, Map as MapIcon, Stamp, Undo2 } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { useConfirm } from "@/context/ConfirmContext";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import { SectionHeading } from "@/components/SectionHeading";
import { CompactCard, COMPACT_GRID_CLASS, CardDetail } from "@/components/InfoBlocks";
import { LandmarkImage } from "@/components/LandmarkMedia";
import { PassportStamp } from "@/components/PassportStamp";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";
import { categoryOf, placeLine, LANDMARK_CATEGORIES } from "@/lib/landmarks";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import ActiveFilterChips from "@/components/ActiveFilterChips";
import useMyLocation from "@/hooks/useMyLocation";
import { fmtDistanceAway } from "@/lib/eventUtils";
import { landmarkSections, landmarkParams } from "@/lib/landmarkFilters";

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
        <CompactCard key={s.landmark_id} testid={`passport-list-item-${s.landmark_id}`} onClick={s.can_open ? () => onOpen(s.landmark_id) : undefined} disabled={!s.can_open}
          thumb={<LandmarkImage lm={{ category: s.category, thumb: s.thumb }} />} title={s.name}>
          <CardDetail icon={categoryOf(s.category).Icon}>{shortDate(s.checked_in_at)}</CardDetail>
          {s.removed && <CardDetail sub testid={`passport-list-removed-${s.landmark_id}`}>Removed landmark</CardDetail>}
          {placeLine(s) && <CardDetail sub>{placeLine(s)}{s.distance_km != null && ` · ${fmtDistanceAway(s.distance_km)}`}</CardDetail>}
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
            {p.stamps.map((s) => (s.can_open ? (
              <button key={s.landmark_id} type="button" onClick={() => onOpen(s.landmark_id)} className="tap-surface rounded-2xl p-1">
                <PassportStamp stamp={s} testid={`passport-stamp-${s.landmark_id}`} />
              </button>
            ) : (
              <div key={s.landmark_id} className="p-1"><PassportStamp stamp={s} testid={`passport-stamp-${s.landmark_id}`} /></div>
            )))}
          </div>
        </section>
      ))}
    </div>
  );
}

const STATUS = {
  pending: { label: "Pending", cls: "border-border bg-muted text-muted-foreground" },
  approved: { label: "Approved", cls: "border-success/50 bg-success/10 text-success" },
  rejected: { label: "Not approved", cls: "border-destructive/50 bg-destructive/10 text-destructive" },
};

// The member's own suggestions and their status (REQ-327); a pending one can be withdrawn (REQ-326).
function MySuggestions() {
  const confirm = useConfirm();
  const { openLandmark } = useLandmarkDrawer();
  const [items, setItems] = useState(null);
  const load = () => api.get("/landmark-suggestions/mine").then(({ data }) => setItems(data.items)).catch(() => setItems([]));
  useEffect(() => { load(); }, []);
  const withdraw = async (s) => {
    const ok = await confirm({ title: "Withdraw this suggestion?", description: `"${s.name}" will be removed from the review queue.`, confirmText: "Withdraw", destructive: true });
    if (!ok) return;
    try {
      await api.delete(`/landmark-suggestions/${s.id}`);
      toast.success("Suggestion withdrawn");
      load();
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't withdraw it. Please try again."));
    }
  };
  if (!items?.length) return null;
  return (
    <section data-testid="my-suggestions" className="mt-10">
      <SectionHeading as="h3" Icon={Landmark} count={items.length} className="mb-4">Suggestions</SectionHeading>
      <div className="flex flex-col gap-3">
        {items.map((s) => {
          const st = STATUS[s.status] || STATUS.pending;
          const cat = categoryOf(s.category);
          return (
            <div key={s.id} data-testid={`my-suggestion-${s.id}`} className="card-cozy flex flex-wrap items-center gap-3 p-4">
              <div className="min-w-0 flex-1">
                <p className="truncate font-fredoka text-body font-semibold text-foreground">{s.name}</p>
                <p className="mt-0.5 flex items-center gap-1.5 font-nunito text-detail text-muted-foreground">
                  <cat.Icon className="icon-sm shrink-0" /> <span className="min-w-0">{cat.label} · {shortDate(s.created_at)}</span>
                </p>
                {s.status === "rejected" && (
                  <p data-testid={`my-suggestion-reason-${s.id}`} className="mt-1 font-nunito text-detail text-foreground/80">
                    {s.reject_reason}{s.reject_note ? `: ${s.reject_note}` : ""}
                  </p>
                )}
              </div>
              <span data-testid={`my-suggestion-status-${s.id}`} className={`rounded-full border-2 px-2.5 py-0.5 font-data text-fine ${st.cls}`}>
                {s.status === "rejected" ? `${st.label} · ${s.reject_reason}` : st.label}
              </span>
              {s.status === "pending" && (
                <button type="button" data-testid={`my-suggestion-withdraw-${s.id}`} onClick={() => withdraw(s)} className="btn-ghost-cozy btn-sm">
                  <Undo2 className="icon-sm" /> Withdraw
                </button>
              )}
              {s.status === "approved" && s.landmark_id && (
                <button type="button" data-testid={`my-suggestion-open-${s.id}`} onClick={() => openLandmark(s.landmark_id)} className="btn-ghost-cozy btn-sm">
                  <Eye className="icon-sm" /> View
                </button>
              )}
            </div>
          );
        })}
      </div>
    </section>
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
  const { me, acquireLocation } = useMyLocation();
  const [search, setSearch] = useState("");
  const [q, setQ] = useState("");
  const [cats, setCats] = useState([]);
  const [countries, setCountries] = useState([]);
  const [sort, setSort] = useState("newest");
  useEffect(() => {
    const t = setTimeout(() => setQ(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);
  useEffect(() => {
    api.get("/landmarks/passport", { params: landmarkParams({ q, cats, countries, sort, me }) })
      .then(({ data: d }) => setData(d)).catch(() => setError(true));
  }, [reload, q, cats, countries, sort, me]);
  const onSort = async (val) => {
    if (val === "nearest" && !(await acquireLocation())) return;
    setSort(val);
  };
  const sections = landmarkSections({ prefix: "garage-lm", cats, setCats, countries, setCountries,
    countryOptions: (data?.countries || []).map((name) => ({ name })), sort, onSort, sorts: ["newest", "oldest", "name", "nearest"], defaultSort: "newest" });
  const filtered = Boolean(q || cats.length || countries.length);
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
          <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="w-full sm:w-64">
              <SearchBox value={search} onValueChange={setSearch} placeholder="Search your landmarks…"
                inputTestid="garage-landmarks-search-input" clearTestid="garage-landmarks-search-clear" />
            </div>
            <FilterSortMenu testid="garage-landmarks-filter-sort" activeCount={cats.length + countries.length + (sort !== "newest" ? 1 : 0)} sections={sections} />
          </div>
          <ActiveFilterChips sections={sections} testid="garage-landmarks-active-filters" />
          {!data.stamps.length && filtered ? (
            <EmptyState testid="passport-filtered-empty" variant="filtered" title="No stamps match" description="Try a different search or filter." />
          ) : mode === "passport" ? <PassportPages stamps={data.stamps} group={group} onOpen={open} /> : <PassportList stamps={data.stamps} onOpen={open} />}
        </>
      )}
      <MySuggestions />
    </div>
  );
}
