import { useEffect, useState } from "react";
import { SectionHeading } from "@/components/SectionHeading";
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
      <SectionHeading as="h3" kicker="recent-comments" Icon={MessageCircle} iconClass="text-foreground" className="mb-3">Recent comments</SectionHeading>
      {failed && <p className="font-nunito text-body text-muted-foreground">Couldn't load recent comments. <button type="button" onClick={load} className="font-semibold text-primary hover:underline">Try again</button></p>}
      {rows && rows.length === 0 && <p className="font-nunito text-body text-muted-foreground">No comments yet.</p>}
      <ul className="flex flex-col gap-2">
        {(rows || []).map((c) => (
          <li key={c.id} className="card-cozy flex items-start justify-between gap-3 p-3">
            <div className="min-w-0">
              <p className="font-nunito text-detail text-muted-foreground">{c.user_name} · {where(c)} · {new Date(c.created_at).toLocaleString()}</p>
              <p className="mt-0.5 break-words font-nunito text-body text-foreground">{c.text}</p>
            </div>
            <button type="button" data-testid={`admin-comment-remove-${c.id}`} onClick={() => remove(c)} className="btn-danger-cozy btn-sm shrink-0"><Trash2 className="icon-sm" /> Remove</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
