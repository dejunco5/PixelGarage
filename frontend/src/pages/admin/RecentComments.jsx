import { useEffect, useState } from "react";
import { toast } from "sonner";
import { MessageCircle, Trash2 } from "lucide-react";
import api from "@/lib/api";
import { useConfirm } from "@/context/ConfirmContext";

const where = (c) => ({ vehicle: "Vehicle", route: "Route", event: "Event", event_photo: "Event photo" }[c.target_type] || c.target_type);

// Admin: the latest 100 comments app-wide, for spotting problems quickly.
export default function RecentComments() {
  const confirm = useConfirm();
  const [rows, setRows] = useState(null);
  const [failed, setFailed] = useState(false);
  const load = () => { setFailed(false); api.get("/admin/comments/recent").then(({ data }) => setRows(data || [])).catch(() => setFailed(true)); };
  useEffect(load, []);
  const remove = async (c) => {
    if (!(await confirm({ title: "Remove this comment?", description: `“${c.text.slice(0, 80)}” by ${c.user_name}`, confirmText: "Remove", destructive: true }))) return;
    try {
      await api.delete(`/comments/${c.id}`);
      setRows((r) => r.filter((x) => x.id !== c.id));
      toast.success("Comment removed");
    } catch {
      toast.error("Couldn't remove it. Please try again.");
    }
  };
  return (
    <div data-testid="admin-recent-comments" className="mt-8">
      <p className="mb-3 flex items-center gap-2 font-fredoka text-lg font-bold text-foreground"><MessageCircle className="h-5 w-5 text-primary" /> Recent comments</p>
      {failed && <p className="font-nunito text-sm text-muted-foreground">Couldn't load recent comments. <button type="button" onClick={load} className="font-semibold text-primary hover:underline">Try again</button></p>}
      {rows && rows.length === 0 && <p className="font-nunito text-sm text-muted-foreground">No comments yet.</p>}
      <ul className="flex flex-col gap-2">
        {(rows || []).map((c) => (
          <li key={c.id} className="card-cozy flex items-start justify-between gap-3 p-3">
            <div className="min-w-0">
              <p className="font-nunito text-xs text-muted-foreground">{c.user_name} · {where(c)} · {new Date(c.created_at).toLocaleString()}</p>
              <p className="mt-0.5 break-words font-nunito text-sm text-foreground">{c.text}</p>
            </div>
            <button type="button" data-testid={`admin-comment-remove-${c.id}`} onClick={() => remove(c)} className="btn-danger-cozy flex shrink-0 items-center gap-1 px-3 py-1.5 text-xs"><Trash2 className="h-3.5 w-3.5" /> Remove</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
