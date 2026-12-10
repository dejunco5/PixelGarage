import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { ChevronUp, ChevronDown, Pencil, Trash2, Plus, Loader2, X, Check } from "lucide-react";
import api from "@/lib/api";
import { useConfirm } from "@/context/ConfirmContext";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";

const typeById = Object.fromEntries(VEHICLE_TYPES.map((t) => [t.id, t]));

export default function NewsSourcesTab() {
  const confirm = useConfirm();
  const [sources, setSources] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [editDraft, setEditDraft] = useState({ name: "", url: "", vehicle_type: "Car" });
  const [newName, setNewName] = useState("");
  const [newUrl, setNewUrl] = useState("");
  const [newType, setNewType] = useState("Car");
  const [adding, setAdding] = useState(false);

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/news-sources");
      setSources(data);
    } catch {
      toast.error("Couldn't load news sources.");
      setSources([]);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const move = async (index, dir) => {
    const swapWith = index + dir;
    if (!sources || swapWith < 0 || swapWith >= sources.length) return;
    const next = [...sources];
    [next[index], next[swapWith]] = [next[swapWith], next[index]];
    setSources(next);
    try {
      await api.post("/admin/news-sources/reorder", { order: next.map((s) => s.id) });
    } catch {
      toast.error("Couldn't save the new order.");
      load();
    }
  };

  const toggleEnabled = async (source, enabled) => {
    setSources((prev) => prev.map((s) => (s.id === source.id ? { ...s, enabled } : s)));
    try {
      await api.post(`/admin/news-sources/${source.id}`, { enabled });
    } catch {
      toast.error(`Couldn't ${enabled ? "enable" : "disable"} ${source.name}.`);
      setSources((prev) => prev.map((s) => (s.id === source.id ? { ...s, enabled: !enabled } : s)));
    }
  };

  const startEdit = (source) => {
    setEditingId(source.id);
    setEditDraft({ name: source.name, url: source.url, vehicle_type: source.vehicle_type || "Car" });
  };

  const saveEdit = async (id) => {
    setBusyId(id);
    try {
      const { data } = await api.post(`/admin/news-sources/${id}`, editDraft);
      setSources((prev) => prev.map((s) => (s.id === id ? data : s)));
      setEditingId(null);
      toast.success("Source updated.");
    } catch (e2) {
      toast.error(typeof e2?.response?.data?.detail === "string" ? e2.response.data.detail : "Couldn't update that source.");
    } finally {
      setBusyId(null);
    }
  };

  const removeSource = async (source) => {
    const ok = await confirm({
      title: `Remove ${source.name}?`,
      description: "This permanently deletes its config. To pause it temporarily instead, use the toggle rather than removing it.",
      confirmText: "Remove source",
      destructive: true,
    });
    if (!ok) return;
    setBusyId(source.id);
    try {
      await api.post(`/admin/news-sources/${source.id}/delete`);
      setSources((prev) => prev.filter((s) => s.id !== source.id));
      toast.success(`Removed ${source.name}.`);
    } catch {
      toast.error("Couldn't remove that source.");
    } finally {
      setBusyId(null);
    }
  };

  const addSource = async (e) => {
    e.preventDefault();
    if (!newName.trim() || !newUrl.trim()) return;
    setAdding(true);
    try {
      const { data } = await api.post("/admin/news-sources", {
        name: newName.trim(), url: newUrl.trim(), vehicle_type: newType,
      });
      setSources((prev) => [...(prev || []), data]);
      setNewName("");
      setNewUrl("");
      setNewType("Car");
      toast.success(`Added ${data.name}.`);
    } catch (e2) {
      toast.error(e2?.response?.data?.detail?.[0]?.msg || e2?.response?.data?.detail || "Couldn't add that source.");
    } finally {
      setAdding(false);
    }
  };

  if (sources === null) {
    return <div className="flex h-40 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>;
  }

  return (
    <div data-testid="admin-news-sources-panel">
      <p className="mb-5 font-nunito text-xs text-muted-foreground">
        RSS feeds powering the Community &gt; News tab. Order here controls display order. Toggle a source off to
        pause it without losing its config, or remove it entirely.
      </p>

      <div className="flex flex-col gap-3">
        {sources.length === 0 ? (
          <p className="font-nunito text-sm text-muted-foreground">No sources configured.</p>
        ) : (
          sources.map((source, i) => (
            <div
              key={source.id}
              data-testid={`admin-news-sources-row-${source.id}`}
              className={`rounded-xl border-2 border-border bg-card p-4 ${source.enabled === false ? "opacity-60" : ""}`}
            >
              {editingId === source.id ? (
                <div className="flex flex-col gap-2">
                  <Input value={editDraft.name} onChange={(e) => setEditDraft((d) => ({ ...d, name: e.target.value }))} placeholder="Name" />
                  <Input value={editDraft.url} onChange={(e) => setEditDraft((d) => ({ ...d, url: e.target.value }))} placeholder="Feed URL" />
                  <Select value={editDraft.vehicle_type} onValueChange={(v) => setEditDraft((d) => ({ ...d, vehicle_type: v }))}>
                    <SelectTrigger data-testid={`admin-news-sources-type-${source.id}`} className="w-full">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="z-[120]">
                      {VEHICLE_TYPES.map((t) => (
                        <SelectItem key={t.id} value={t.id}>{t.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <div className="flex gap-2">
                    <button
                      data-testid={`admin-news-sources-save-${source.id}`}
                      onClick={() => saveEdit(source.id)}
                      disabled={busyId === source.id}
                      className="flex items-center gap-1.5 rounded-lg border-2 border-primary bg-primary px-3 py-1.5 font-fredoka text-xs font-bold text-primary-foreground disabled:opacity-60"
                    >
                      <Check className="h-3.5 w-3.5" /> Save
                    </button>
                    <button
                      onClick={() => setEditingId(null)}
                      className="flex items-center gap-1.5 rounded-lg border-2 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-bold text-muted-foreground hover:bg-muted"
                    >
                      <X className="h-3.5 w-3.5" /> Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-fredoka text-sm font-bold text-foreground">{source.name}</p>
                      {(() => {
                        const t = typeById[source.vehicle_type] || typeById.Car;
                        return (
                          <span
                            data-testid={`admin-news-sources-type-badge-${source.id}`}
                            className="inline-flex items-center gap-1 rounded-full border border-border bg-muted px-2 py-0.5 font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground"
                          >
                            <t.Icon className="h-3 w-3" /> {t.label}
                          </span>
                        );
                      })()}
                    </div>
                    <p className="truncate font-nunito text-xs text-muted-foreground">{source.url}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <Switch
                      data-testid={`admin-news-sources-enabled-${source.id}`}
                      checked={source.enabled !== false}
                      onCheckedChange={(v) => toggleEnabled(source, v)}
                      aria-label={source.enabled === false ? "Enable source" : "Disable source"}
                    />
                    <button
                      data-testid={`admin-news-sources-up-${source.id}`}
                      onClick={() => move(i, -1)}
                      disabled={i === 0}
                      aria-label="Move up"
                      className="flex h-8 w-8 items-center justify-center rounded-lg border-2 border-border bg-card text-muted-foreground hover:bg-muted disabled:opacity-30"
                    >
                      <ChevronUp className="h-4 w-4" />
                    </button>
                    <button
                      data-testid={`admin-news-sources-down-${source.id}`}
                      onClick={() => move(i, 1)}
                      disabled={i === sources.length - 1}
                      aria-label="Move down"
                      className="flex h-8 w-8 items-center justify-center rounded-lg border-2 border-border bg-card text-muted-foreground hover:bg-muted disabled:opacity-30"
                    >
                      <ChevronDown className="h-4 w-4" />
                    </button>
                    <button
                      data-testid={`admin-news-sources-edit-${source.id}`}
                      onClick={() => startEdit(source)}
                      aria-label="Edit"
                      className="flex h-8 w-8 items-center justify-center rounded-lg border-2 border-border bg-card text-muted-foreground hover:bg-muted"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                    <button
                      data-testid={`admin-news-sources-delete-${source.id}`}
                      onClick={() => removeSource(source)}
                      disabled={busyId === source.id}
                      aria-label="Remove"
                      className="flex h-8 w-8 items-center justify-center rounded-lg border-2 border-destructive/50 bg-destructive/10 text-destructive hover:bg-destructive/20 disabled:opacity-60"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>

      <form onSubmit={addSource} className="mt-5 flex flex-col gap-2 rounded-xl border-2 border-dashed border-border p-4 sm:flex-row sm:items-center">
        <Input
          data-testid="admin-news-sources-add-name"
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          placeholder="Source name"
          className="sm:flex-1"
        />
        <Input
          data-testid="admin-news-sources-add-url"
          value={newUrl}
          onChange={(e) => setNewUrl(e.target.value)}
          placeholder="RSS feed URL"
          className="sm:flex-1"
        />
        <Select value={newType} onValueChange={setNewType}>
          <SelectTrigger data-testid="admin-news-sources-add-type" className="sm:w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent className="z-[120]">
            {VEHICLE_TYPES.map((t) => (
              <SelectItem key={t.id} value={t.id}>{t.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <button
          type="submit"
          data-testid="admin-news-sources-add"
          disabled={adding}
          className="flex shrink-0 items-center justify-center gap-1.5 rounded-lg border-2 border-primary bg-primary px-3 py-1.5 font-fredoka text-xs font-bold text-primary-foreground disabled:opacity-60"
        >
          <Plus className="h-3.5 w-3.5" /> Add source
        </button>
      </form>
    </div>
  );
}
