import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Ban, User } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { SETTINGS_TILE } from "@/components/SettingsDisclosure";

// Settings list of blocked members with Unblock.
export default function BlockedMembers() {
  const [rows, setRows] = useState(null);
  const [failed, setFailed] = useState(false);
  const load = () => { setFailed(false); api.get("/me/blocks").then(({ data }) => setRows(data || [])).catch(() => setFailed(true)); };
  useEffect(load, []);
  const unblock = async (u) => {
    try {
      await api.delete(`/users/${u.user_id}/block`);
      setRows((r) => r.filter((x) => x.user_id !== u.user_id));
      toast.success(`${u.name || "Member"} unblocked`);
    } catch {
      toast.error("Couldn't unblock. Please try again.");
    }
  };
  return (
    <div data-testid="settings-blocked" className={SETTINGS_TILE}>
      <p className="flex items-center gap-2 font-fredoka text-body font-semibold text-foreground"><Ban className="icon-md text-muted-foreground" /> Blocked members</p>
      <p className="mt-1 font-nunito text-detail text-muted-foreground">You don't see their comments, and they can't comment on your posts.</p>
      {failed && <p className="mt-3 font-nunito text-body text-muted-foreground">Couldn't load your blocked list. <button type="button" onClick={load} className="font-semibold text-primary hover:underline">Try again</button></p>}
      {rows && rows.length === 0 && <p className="mt-3 font-nunito text-body text-muted-foreground">You haven't blocked anyone.</p>}
      <ul className="mt-3 flex flex-col gap-2">
        {(rows || []).map((u) => (
          <li key={u.user_id} className="flex items-center justify-between gap-3">
            <span className="flex items-center gap-2 font-fredoka text-body text-foreground">
              {u.picture ? <img src={mediaUrl(u.picture)} alt="" className="h-7 w-7 rounded-full object-cover" /> : <span className="flex h-7 w-7 items-center justify-center rounded-full bg-muted text-foreground"><User className="icon-sm" /></span>}
              {u.name || "Member"}
            </span>
            <button type="button" data-testid={`unblock-${u.user_id}`} onClick={() => unblock(u)} className="btn-ghost-cozy btn-sm">Unblock</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
