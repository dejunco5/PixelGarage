import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Wand2, Loader2, Plus, Trash2, Send, Save } from "lucide-react";
import api from "@/lib/api";
import { useConfirm } from "@/context/ConfirmContext";
import { NoteCard, KIND_META } from "@/pages/WhatsNewPage";

const EMPTY = { title: "", summary: "", items: [] };
const errMsg = (e, fb) => (typeof e.response?.data?.detail === "string" ? e.response.data.detail : fb);
const inputCls = "w-full rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-sm text-foreground focus:border-primary focus:outline-none";

function ItemsEditor({ items, onChange }) {
  const set = (i, patch) => onChange(items.map((it, j) => (j === i ? { ...it, ...patch } : it)));
  return (
    <div className="space-y-2" data-testid="wn-items">
      {items.map((it, i) => (
        <div key={i} className="flex items-start gap-2">
          <select aria-label="Change type" data-testid={`wn-item-kind-${i}`} value={it.kind} onChange={(e) => set(i, { kind: e.target.value })} className="w-32 shrink-0 rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-sm text-foreground focus:border-primary focus:outline-none">
            {Object.entries(KIND_META).map(([k, m]) => <option key={k} value={k}>{m.label}</option>)}
          </select>
          <input aria-label="Change description" data-testid={`wn-item-text-${i}`} value={it.text} onChange={(e) => set(i, { text: e.target.value })} className={`${inputCls} min-w-0 flex-1`} maxLength={300} />
          <button type="button" aria-label="Remove change" data-testid={`wn-item-remove-${i}`} onClick={() => onChange(items.filter((_, j) => j !== i))} className="btn-ghost-cozy flex shrink-0 items-center px-3 py-2">
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      ))}
      <button type="button" data-testid="wn-item-add" onClick={() => onChange([...items, { kind: "improved", text: "" }])} className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm">
        <Plus className="h-4 w-4" /> Add change
      </button>
    </div>
  );
}

export default function WhatsNewTab() {
  const confirm = useConfirm();
  const [notes, setNotes] = useState([]);
  const [since, setSince] = useState("");
  const [editing, setEditing] = useState(null); // { id?, title, summary, items }
  const [rough, setRough] = useState("");
  const [suggestion, setSuggestion] = useState("");
  const [busy, setBusy] = useState("");

  const load = useCallback(() => api.get("/admin/whats-new").then(({ data }) => { setNotes(data.notes); setSince(data.since); }), []);
  useEffect(() => { load(); }, [load]);

  const draft = async (revise) => {
    setBusy(revise ? "revise" : "draft");
    try {
      const body = revise ? { current: editing, suggestion } : { notes: rough };
      const { data } = await api.post("/admin/whats-new/draft", body);
      setEditing((cur) => ({ ...(cur || {}), ...data }));
      if (revise) setSuggestion("");
    } catch (e) {
      toast.error(errMsg(e, "Couldn't draft notes."));
    } finally { setBusy(""); }
  };

  const save = async () => {
    setBusy("save");
    try {
      const body = { title: editing.title, summary: editing.summary, items: editing.items.filter((i) => i.text.trim()) };
      const { data } = editing.id ? await api.put(`/admin/whats-new/${editing.id}`, body) : await api.post("/admin/whats-new", body);
      setEditing(data);
      toast.success("Draft saved");
      load();
      return data;
    } catch (e) {
      toast.error(errMsg(e, "Couldn't save the draft."));
      return null;
    } finally { setBusy(""); }
  };

  const publish = async () => {
    const ok = await confirm({ title: "Publish to everyone?", description: "Members get a bell notification and a push (if they allow them).", confirmText: "Publish", destructive: false });
    if (!ok) return;
    const saved = await save();
    if (!saved) return;
    setBusy("publish");
    try {
      await api.post(`/admin/whats-new/${saved.id}/publish`);
      toast.success("Published — members are being notified");
      setEditing(null);
      load();
    } catch (e) {
      toast.error(errMsg(e, "Couldn't publish."));
    } finally { setBusy(""); }
  };

  const remove = async (n) => {
    if (!(await confirm({ title: "Delete this draft?", confirmText: "Delete" }))) return;
    try { await api.delete(`/admin/whats-new/${n.id}`); if (editing?.id === n.id) setEditing(null); load(); }
    catch (e) { toast.error(errMsg(e, "Couldn't delete.")); }
  };

  return (
    <div data-testid="admin-whats-new" className="space-y-6">
      {!editing ? (
        <div className="card-cozy space-y-3 p-5">
          <p className="font-nunito text-sm text-muted-foreground">
            Draft with AI reads the change log {since ? `since your last release (${since})` : "so far"} using your own Gemini key — or type rough notes below to draft from instead.
          </p>
          <textarea data-testid="wn-rough-notes" value={rough} onChange={(e) => setRough(e.target.value)} rows={3} maxLength={6000} placeholder="Optional rough notes…" className={inputCls} />
          <div className="flex flex-wrap gap-2">
            <button type="button" data-testid="wn-draft-ai" onClick={() => draft(false)} disabled={!!busy} className="btn-primary-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-60">
              {busy === "draft" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />} Draft with AI
            </button>
            <button type="button" data-testid="wn-new-blank" onClick={() => setEditing({ ...EMPTY })} className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm">
              <Plus className="h-4 w-4" /> Write manually
            </button>
          </div>
        </div>
      ) : (
        <div className="card-cozy space-y-4 p-5" data-testid="wn-editor">
          <input data-testid="wn-title" value={editing.title} onChange={(e) => setEditing({ ...editing, title: e.target.value })} placeholder="Title" maxLength={120} className={`${inputCls} font-fredoka text-base font-bold`} />
          <textarea data-testid="wn-summary" value={editing.summary} onChange={(e) => setEditing({ ...editing, summary: e.target.value })} rows={2} maxLength={600} placeholder="Short summary (shown in the notification)" className={inputCls} />
          <ItemsEditor items={editing.items} onChange={(items) => setEditing({ ...editing, items })} />
          <div className="space-y-2 rounded-xl border-2 border-dashed border-border p-3">
            <p className="font-fredoka text-sm font-semibold text-foreground">Suggest edits to the AI</p>
            <textarea data-testid="wn-suggestion" value={suggestion} onChange={(e) => setSuggestion(e.target.value)} rows={2} maxLength={1000} placeholder='e.g. "Shorter, and lead with the new sorting"' className={inputCls} />
            <button type="button" data-testid="wn-revise-ai" onClick={() => draft(true)} disabled={!!busy || !suggestion.trim()} className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-60">
              {busy === "revise" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />} Revise with AI
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" data-testid="wn-cancel" onClick={() => setEditing(null)} className="btn-ghost-cozy px-4 py-2 text-sm">Cancel</button>
            <button type="button" data-testid="wn-save" onClick={save} disabled={!!busy || !editing.title.trim()} className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-60">
              <Save className="h-4 w-4" /> Save draft
            </button>
            <button type="button" data-testid="wn-publish" onClick={publish} disabled={!!busy || !editing.title.trim()} className="btn-primary-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-60">
              {busy === "publish" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />} Publish
            </button>
          </div>
          <p className="font-vt323 text-sm uppercase tracking-widest text-muted-foreground">Preview</p>
          <NoteCard note={editing} testid="wn-preview" />
        </div>
      )}

      <div className="space-y-3" data-testid="wn-list">
        {notes.map((n) => (
          <div key={n.id} className="flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-card px-4 py-3">
            <div className="min-w-0">
              <p className="truncate font-fredoka text-sm font-semibold text-foreground">{n.title}</p>
              <p className="font-vt323 text-xs uppercase tracking-widest text-muted-foreground">{n.status === "published" ? `v${n.version || "—"} · Published ${n.published_at?.slice(0, 10)}` : "Draft — version is set automatically on publish"}</p>
            </div>
            {n.status === "draft" && (
              <div className="flex shrink-0 gap-2">
                <button type="button" data-testid={`wn-edit-${n.id}`} onClick={() => setEditing(n)} className="btn-ghost-cozy px-3 py-1.5 text-xs">Edit</button>
                <button type="button" data-testid={`wn-delete-${n.id}`} onClick={() => remove(n)} className="btn-danger-cozy px-3 py-1.5 text-xs">Delete</button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
