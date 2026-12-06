import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Aperture, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiError } from "@/lib/api";
import { useConfirm } from "@/context/ConfirmContext";

// "Scan this photo": AI identifies a hand-entered vehicle; its details are replaced and it becomes Scanned.
export default function ScanPhotoButton({ item, onScanned }) {
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const confirm = useConfirm();

  const run = async () => {
    const ok = await confirm({
      title: "Scan this photo with AI?",
      description: "AI will identify the vehicle and replace the details you entered. Your notes and traits stay.",
      confirmText: "Scan photo",
    });
    if (!ok) return;
    setBusy(true);
    try {
      const { data } = await api.post(`/garage/${item.id}/scan-photo`);
      toast.success(`Scanned: ${data.record.make} ${data.record.model}`);
      onScanned?.(data.record);
    } catch (err) {
      const d = err.response?.data?.detail;
      if (d?.code === "own_key_required" || d?.code === "own_key") {
        toast.error(d.message, { action: { label: d.code === "own_key" ? "Update key" : "Add key", onClick: () => navigate("/settings#ai-key") }, duration: 10000 });
      } else {
        toast.error(formatApiError(d) || "Couldn't scan this photo. Please try again.");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <button type="button" data-testid="info-scan-photo-btn" onClick={run} disabled={busy} className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-60">
      {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Aperture className="h-4 w-4" />} Scan this photo
    </button>
  );
}
