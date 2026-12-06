import { useCallback, useEffect, useRef, useState } from "react";
import { Download, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiError } from "@/lib/api";

const fmt = (iso) => (iso ? new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "");
const mb = (n) => (!n ? "" : n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / (1024 * 1024)).toFixed(n > 10 * 1024 * 1024 ? 0 : 1)} MB`);

// Background data export: prepare once a day, then download while it's kept (24h).
export default function DataExportButton({ disabled }) {
  const [job, setJob] = useState(null);
  const [starting, setStarting] = useState(false);
  const autoDownload = useRef(false);

  const download = useCallback((j) => {
    const a = document.createElement("a");
    a.href = `${api.defaults.baseURL}/account/export/${j.id}/download`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }, []);

  const refresh = useCallback(async () => {
    try {
      const { data } = await api.get("/account/export");
      setJob(data);
      if (data.status === "ready" && autoDownload.current) {
        autoDownload.current = false;
        toast.success("Your data export is ready, downloading now");
        download(data);
      } else if (data.status === "failed" && autoDownload.current) {
        autoDownload.current = false;
        toast.error("Your export couldn't be prepared. Please try again.");
      }
    } catch {
      /* keep last known state */
    }
  }, [download]);

  useEffect(() => {
    if (!disabled) refresh();
  }, [disabled, refresh]);

  useEffect(() => {
    if (job?.status !== "running") return undefined;
    const t = setInterval(refresh, 3000);
    return () => clearInterval(t);
  }, [job?.status, refresh]);

  const start = async () => {
    setStarting(true);
    try {
      const { data } = await api.post("/account/export");
      autoDownload.current = true;
      setJob(data);
      toast.message("Preparing your export. It'll download automatically when ready.");
    } catch (err) {
      const d = err.response?.data?.detail;
      if (d?.export) setJob(d.export);
      toast.error(d?.message || formatApiError(d) || "Couldn't start your export. Please try again.");
    } finally {
      setStarting(false);
    }
  };

  const status = job?.status;
  const running = status === "running";
  const ready = status === "ready";
  const limited = !!job?.next_available_at && !ready && !running;

  return (
    <div className="flex shrink-0 flex-col items-end gap-1">
      <button
        data-testid="export-data-btn"
        onClick={ready ? () => download(job) : start}
        disabled={disabled || starting || running || limited}
        title={disabled ? "Available after signing up" : undefined}
        className="flex items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2 disabled:pointer-events-none disabled:opacity-50"
      >
        {running || starting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
        {running || starting ? "Preparing…" : ready ? "Download ZIP" : "Export ZIP"}
      </button>
      {!disabled && (ready || limited || running) && (
        <p data-testid="export-status-note" className="max-w-[16rem] text-right font-nunito text-xs text-muted-foreground">
          {running && "Preparing in the background. You can keep using the app."}
          {ready && `Ready${job.size ? ` (${mb(job.size)})` : ""}. Available until ${fmt(job.expires_at)}.`}
          {limited && `One export per day. Next export available ${fmt(job.next_available_at)}.`}
        </p>
      )}
    </div>
  );
}
