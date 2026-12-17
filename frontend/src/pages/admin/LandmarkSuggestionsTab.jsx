import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, Loader2, MapPin, X, AlertTriangle, User, Eye } from "lucide-react";
import api, { formatApiError, mediaUrl } from "@/lib/api";
import EventLocationPicker from "@/components/EventLocationPicker";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";
import { LANDMARK_CATEGORIES, categoryOf } from "@/lib/landmarks";
import { Badge, pokeBadge } from "./shared";

const inputCls = "w-full min-w-0 rounded-xl border-2 border-border bg-background px-3 py-2 font-nunito text-body text-foreground outline-none focus:border-primary";
const labelCls = "font-data text-detail text-muted-foreground";
const REJECT_REASONS = ["Not a landmark", "Already listed", "Wrong location", "Not appropriate", "Other"];
const RADIUS = { race_tracks: 1500, roads_passes: 500, car_culture: 250, garages: 200, transport_museums: 300, airports: 3000, marinas_harbours: 1000, heritage_rail: 300, space: 1000, cycling: 300, offroad: 1000 };

function historyLine(h = {}) {
  const parts = [["approved", "approved"], ["rejected", "not approved"], ["pending", "pending"], ["withdrawn", "withdrawn"]]
    .filter(([k]) => h[k]).map(([k, label]) => `${h[k]} ${label}`);
  return parts.join(" · ");
}

function SuggestionCard({ s, onDone }) {
  const { openLandmark } = useLandmarkDrawer();
  const [name, setName] = useState(s.name);
  const [category, setCategory] = useState(s.category);
  const [pos, setPos] = useState({ lat: s.lat, lng: s.lng });
  const [radius, setRadius] = useState(s.default_radius_m);
  const [reason, setReason] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(null);

  const approve = async () => {
    setBusy("approve");
    try {
      await api.post(`/admin/landmark-suggestions/${s.id}/approve`, { name: name.trim(), category, lat: pos.lat, lng: pos.lng, radius_m: Number(radius) });
      toast.success("Landmark approved");
      pokeBadge();
      onDone(s.id);
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't approve it. Please try again."));
    } finally { setBusy(null); }
  };
  const reject = async () => {
    if (!reason) return toast.error("Choose a reason first.");
    setBusy("reject");
    try {
      await api.post(`/admin/landmark-suggestions/${s.id}/reject`, { reason, note: note.trim() || null });
      toast.success("Suggestion rejected");
      pokeBadge();
      onDone(s.id);
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't reject it. Please try again."));
    } finally { setBusy(null); }
  };

  const cat = categoryOf(s.category);
  return (
    <div data-testid={`admin-suggestion-${s.id}`} className="rounded-xl border-2 border-l-4 border-border border-l-primary bg-card p-4">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <Badge tone="primary"><cat.Icon className="icon-sm" /> {cat.label}</Badge>
        <span className="font-nunito text-detail text-muted-foreground">{new Date(s.created_at).toLocaleDateString()}</span>
      </div>
      <p className="font-fredoka text-body font-semibold text-foreground">{s.name}</p>
      <p data-testid={`admin-suggestion-suggester-${s.id}`} className="mt-0.5 flex flex-wrap items-center gap-1.5 font-nunito text-detail text-muted-foreground">
        <User className="icon-sm" /> {s.user_name} · level {s.suggester?.level}{historyLine(s.suggester?.history) && ` · ${historyLine(s.suggester.history)}`}
      </p>
      <p className="mt-2 font-nunito text-body text-foreground/80">{s.reason}</p>
      {(s.city || s.country) && (
        <p className="mt-1 flex items-center gap-1.5 font-nunito text-detail text-muted-foreground"><MapPin className="icon-sm" /> {[s.city, s.country].filter(Boolean).join(" · ")}</p>
      )}
      <div className="mt-3 grid gap-4 lg:grid-cols-2">
        <div className="flex flex-col gap-2">
          {s.photo && <img src={mediaUrl(s.photo)} alt="" data-testid={`admin-suggestion-photo-${s.id}`} className="h-40 w-full rounded-xl border-2 border-border object-cover" />}
          <EventLocationPicker lat={pos.lat} lng={pos.lng} precision="exact" flyToken={0} onPick={(lat, lng) => setPos({ lat, lng })} />
          <p className="font-nunito text-detail text-muted-foreground">Tap the map to move the pin.</p>
        </div>
        <div className="flex min-w-0 flex-col gap-3">
          <label className="flex flex-col gap-1"><span className={labelCls}>Name</span>
            <input data-testid={`admin-suggestion-name-${s.id}`} className={inputCls} value={name} maxLength={120} onChange={(e) => setName(e.target.value)} />
          </label>
          <label className="flex flex-col gap-1"><span className={labelCls}>Category</span>
            <select data-testid={`admin-suggestion-category-${s.id}`} className={inputCls} value={category}
              onChange={(e) => { setCategory(e.target.value); setRadius(RADIUS[e.target.value]); }}>
              {LANDMARK_CATEGORIES.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1"><span className={labelCls}>Check-in radius (m)</span>
            <input data-testid={`admin-suggestion-radius-${s.id}`} type="number" min={50} max={10000} className={inputCls} value={radius} onChange={(e) => setRadius(e.target.value)} />
          </label>
          {s.duplicates?.length > 0 && (
            <div data-testid={`admin-suggestion-duplicates-${s.id}`} className="rounded-lg border-2 border-dashed border-warning/50 bg-warning/10 p-2.5">
              <p className="flex items-center gap-1.5 font-data text-detail text-foreground"><AlertTriangle className="icon-sm text-warning" /> Possible duplicates</p>
              <ul className="mt-1 space-y-1">
                {s.duplicates.map((d) => (
                  <li key={d.id} className="flex items-center justify-between gap-2 font-nunito text-detail">
                    {d.kind === "landmark"
                      ? <button type="button" onClick={() => openLandmark(d.id)} className="min-w-0 truncate text-left text-primary hover:underline">{d.name}</button>
                      : <span className="min-w-0 truncate text-foreground">{d.name} (pending)</span>}
                    <span className="shrink-0 font-data text-muted-foreground">{d.distance_m} m</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
      <div className="mt-3 flex flex-col gap-3 border-t-2 border-dashed border-border pt-3">
        <button type="button" data-testid={`admin-suggestion-approve-${s.id}`} disabled={!!busy} onClick={approve} className="btn-primary-cozy btn-sm w-fit disabled:opacity-50">
          {busy === "approve" ? <Loader2 className="icon-sm animate-spin" /> : <Check className="icon-sm" />} Approve
        </button>
        <div className="flex flex-wrap items-center gap-2">
          <select data-testid={`admin-suggestion-reject-reason-${s.id}`} className={`${inputCls} w-auto`} value={reason} onChange={(e) => setReason(e.target.value)}>
            <option value="">Reject reason…</option>
            {REJECT_REASONS.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
          <input data-testid={`admin-suggestion-reject-note-${s.id}`} className={`${inputCls} min-w-[10rem] flex-1`} maxLength={280} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Optional note" />
          <button type="button" data-testid={`admin-suggestion-reject-${s.id}`} disabled={!!busy} onClick={reject} className="btn-danger-cozy btn-sm disabled:opacity-50">
            {busy === "reject" ? <Loader2 className="icon-sm animate-spin" /> : <X className="icon-sm" />} Reject
          </button>
        </div>
      </div>
    </div>
  );
}

// Admin → Landmarks: pending member suggestions, oldest first (REQ-322).
export default function LandmarkSuggestionsTab() {
  const [items, setItems] = useState(null);
  const load = useCallback(() => {
    api.get("/admin/landmark-suggestions").then(({ data }) => setItems(data.items || [])).catch(() => { setItems([]); toast.error("Couldn't load suggestions."); });
  }, []);
  useEffect(() => { load(); }, [load]);
  if (items === null) return <div className="flex h-40 items-center justify-center"><Loader2 className="icon-xl animate-spin text-muted-foreground" /></div>;
  return (
    <>
      <div data-testid="admin-suggestions-list" className="flex flex-col gap-3">
        {items.length === 0
          ? <p className="font-nunito text-body text-muted-foreground">No landmark suggestions waiting.</p>
          : items.map((s) => <SuggestionCard key={s.id} s={s} onDone={(id) => setItems((x) => x.filter((i) => i.id !== id))} />)}
      </div>
      <HiddenLandmarks />
    </>
  );
}

// Hidden landmarks (Phase 28): restore from here or from the landmark's own Manage section.
function HiddenLandmarks() {
  const { openLandmark } = useLandmarkDrawer();
  const [items, setItems] = useState(null);
  const load = useCallback(() => {
    api.get("/admin/landmarks/hidden").then(({ data }) => setItems(data.items || [])).catch(() => setItems([]));
  }, []);
  useEffect(() => { load(); }, [load]);
  const restore = async (lm) => {
    try {
      await api.post(`/admin/landmarks/${lm.id}/restore`);
      toast.success("Landmark restored");
      load();
    } catch (e) {
      toast.error(formatApiError(e?.response?.data?.detail ?? "Couldn't restore it. Please try again."));
    }
  };
  if (!items?.length) return null;
  return (
    <section data-testid="admin-hidden-landmarks" className="mt-8">
      <h3 className="mb-3 font-fredoka text-sub font-semibold text-foreground">Hidden Landmarks</h3>
      <div className="flex flex-col gap-2">
        {items.map((lm) => (
          <div key={lm.id} data-testid={`admin-hidden-landmark-${lm.id}`} className="flex flex-wrap items-center gap-3 rounded-xl border-2 border-border bg-card p-3">
            <button type="button" onClick={() => openLandmark(lm.id, { onChanged: load })} className="min-w-0 flex-1 text-left">
              <p className="truncate font-fredoka text-body font-semibold text-foreground">{lm.name}</p>
              <p className="font-nunito text-detail text-muted-foreground">{categoryOf(lm.category).label} · {(lm.checkin_count || 0).toLocaleString()} check-ins</p>
            </button>
            <button type="button" data-testid={`admin-hidden-landmark-restore-${lm.id}`} onClick={() => restore(lm)} className="btn-ghost-cozy btn-sm">
              <Eye className="icon-sm" /> Restore
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
