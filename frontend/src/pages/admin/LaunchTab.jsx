import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { Rocket, Check, Loader2, CircleDashed } from "lucide-react";
import api from "@/lib/api";

export default function LaunchTab() {
  const [items, setItems] = useState([]);
  const [totals, setTotals] = useState({ total: 0, done: 0 });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/launch-checklist");
      setItems(data.items || []);
      setTotals({ total: data.total || 0, done: data.done || 0 });
    } catch {
      toast.error("Couldn't load the launch checklist.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const toggle = async (item) => {
    setBusy(item.id);
    const next = !item.done;
    // Optimistic update.
    setItems((list) => list.map((x) => (x.id === item.id ? { ...x, done: next } : x)));
    setTotals((t) => ({ ...t, done: t.done + (next ? 1 : -1) }));
    try {
      await api.post("/admin/launch-checklist/toggle", { item_id: item.id, done: next });
    } catch {
      toast.error("Couldn't save. Reverting.");
      load();
    } finally {
      setBusy(null);
    }
  };

  if (loading) {
    return (
      <div className="flex h-40 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
      </div>
    );
  }

  const groups = [...new Set(items.map((i) => i.group))];
  const pct = totals.total ? Math.round((totals.done / totals.total) * 100) : 0;
  const allDone = totals.total > 0 && totals.done === totals.total;

  return (
    <div data-testid="admin-launch-panel" className="space-y-6">
      <div className="rounded-2xl border-2 border-border bg-card p-5">
        <div className="mb-3 flex items-center gap-3">
          <span className={`flex h-10 w-10 items-center justify-center rounded-xl ${allDone ? "bg-primary text-primary-foreground" : "bg-primary/15 text-primary"}`}>
            <Rocket className="h-5 w-5" />
          </span>
          <div>
            <h2 className="font-fredoka text-lg font-bold text-foreground">Production launch checklist</h2>
            <p className="font-nunito text-sm text-muted-foreground">
              {allDone ? "All set — you're clear for launch." : `${totals.done} of ${totals.total} steps complete`}
            </p>
          </div>
          <span data-testid="admin-launch-progress" className="ml-auto font-fredoka text-2xl font-bold text-foreground">{pct}%</span>
        </div>
        <div className="h-2.5 w-full overflow-hidden rounded-full bg-muted">
          <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${pct}%` }} />
        </div>
      </div>

      {groups.map((group) => (
        <div key={group} className="space-y-2">
          <h3 className="font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">{group}</h3>
          {items.filter((i) => i.group === group).map((item) => (
            <button
              key={item.id}
              type="button"
              data-testid={`admin-launch-item-${item.id}`}
              onClick={() => toggle(item)}
              disabled={busy === item.id}
              className={`flex w-full items-start gap-3 rounded-xl border-2 p-3 text-left transition-colors disabled:opacity-60 ${item.done ? "border-primary/40 bg-primary/5" : "border-border bg-card hover:bg-muted"}`}
            >
              <span className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border-2 ${item.done ? "border-primary bg-primary text-primary-foreground" : "border-border text-transparent"}`}>
                {busy === item.id ? <Loader2 className="h-3 w-3 animate-spin text-primary" /> : item.done ? <Check className="h-3.5 w-3.5" /> : <CircleDashed className="h-3 w-3 text-muted-foreground" />}
              </span>
              <span className="min-w-0">
                <span className={`font-nunito text-sm ${item.done ? "text-muted-foreground line-through" : "font-semibold text-foreground"}`}>{item.label}</span>
                {item.done && item.updated_by && (
                  <span className="mt-0.5 block font-nunito text-xs text-muted-foreground">
                    ✓ {item.updated_by}{item.updated_at ? ` · ${new Date(item.updated_at).toLocaleDateString()}` : ""}
                  </span>
                )}
              </span>
            </button>
          ))}
        </div>
      ))}
    </div>
  );
}
