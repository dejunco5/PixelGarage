import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { Flag, Archive, ArchiveRestore, Eye, Loader2, ShieldCheck, Trash2 } from "lucide-react";
import api from "@/lib/api";
import { useConfirm } from "@/context/ConfirmContext";
import { Badge, pokeBadge } from "./shared";
import RecentComments from "./RecentComments";

export default function ReportsTab() {
  const confirm = useConfirm();
  const [reports, setReports] = useState([]);
  const [archived, setArchived] = useState(false);
  const [loading, setLoading] = useState(false);
  const [busyReport, setBusyReport] = useState(null);

  const loadReports = useCallback(async (arch = false) => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/reports?archived=${arch}`);
      setReports(data.reports || []);
    } catch {
      toast.error("Couldn't load reports.");
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { loadReports(archived); }, [archived, loadReports]);

  const clearReports = async (r) => {
    const key = `${r.target_type}:${r.target_id}`;
    setBusyReport(key);
    try {
      await api.post("/admin/reports/clear", { target_type: r.target_type, target_id: r.target_id });
      setReports((list) => list.filter((x) => `${x.target_type}:${x.target_id}` !== key));
      toast.success("Reports cleared");
      pokeBadge();
    } catch {
      toast.error("Couldn't clear reports. Please try again.");
    } finally { setBusyReport(null); }
  };

  const reopenReports = async (r) => {
    const key = `${r.target_type}:${r.target_id}`;
    setBusyReport(key);
    try {
      await api.post("/admin/reports/reopen", { target_type: r.target_type, target_id: r.target_id });
      setReports((list) => list.filter((x) => `${x.target_type}:${x.target_id}` !== key));
      toast.success("Report reopened");
      pokeBadge();
    } catch {
      toast.error("Couldn't reopen that report. Please try again.");
    } finally { setBusyReport(null); }
  };

  const deleteReported = async (r) => {
    const key = `${r.target_type}:${r.target_id}`;
    const label = r.content?.title || `this ${r.target_type}`;
    const owner = r.content?.owner_name ? ` from ${r.content.owner_name}'s account` : "";
    const ok = await confirm({
      title: `Delete this ${r.target_type === "event_photo" ? "photo" : r.target_type}?`,
      description: `“${label}” will be permanently deleted${owner}. This can't be undone.`,
      confirmText: "Delete", destructive: true, holdToConfirm: true,
    });
    if (!ok) return;
    setBusyReport(key);
    const path = r.target_type === "vehicle" ? `/garage/${r.target_id}` : r.target_type === "route" ? `/routes/${r.target_id}` : r.target_type === "event_photo" ? `/event-photos/${r.target_id}` : r.target_type === "comment" ? `/comments/${r.target_id}` : `/events/${r.target_id}`;
    try {
      await api.delete(path);
      await api.post("/admin/reports/clear", { target_type: r.target_type, target_id: r.target_id });
      setReports((list) => list.filter((x) => `${x.target_type}:${x.target_id}` !== key));
      toast.success(r.target_type === "event_photo" ? "Photo deleted" : `${r.target_type[0].toUpperCase() + r.target_type.slice(1)} deleted`);
      pokeBadge();
    } catch {
      toast.error("Couldn't delete that content. Please try again.");
    } finally { setBusyReport(null); }
  };

  if (loading) return <div className="flex h-40 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>;
  return (
        <div className="flex flex-col gap-3">
          <div className="flex rounded-xl border-2 border-border bg-card p-1">
            <button
              data-testid="admin-reports-filter-active"
              onClick={() => setArchived(false)}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${!archived ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
            >
              <Flag className="h-3.5 w-3.5" /> Open
            </button>
            <button
              data-testid="admin-reports-filter-archived"
              onClick={() => setArchived(true)}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${archived ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
            >
              <Archive className="h-3.5 w-3.5" /> Cleared
            </button>
          </div>
          <div data-testid="admin-reports-list" className="flex flex-col gap-3">
          {reports.length === 0 ? (
            <p className="font-nunito text-sm text-muted-foreground">{archived ? "No cleared reports yet." : "No open reports."}</p>
          ) : (
            reports.map((r) => {
              const key = `${r.target_type}:${r.target_id}`;
              const c = r.content;
              const link = c
                ? (r.target_type === "vehicle" ? `/u/${c.owner_id}` : r.target_type === "route" ? `/routes/${r.target_id}` : r.target_type === "event_photo" ? `/events/${c.event_id}` : r.target_type === "comment" ? (c.link || "/feed") : `/feed?view=events`)
                : null;
              return (
                <div
                  key={key}
                  data-testid={`admin-report-${r.target_type}-${r.target_id}`}
                  className="rounded-xl border-2 border-l-4 border-border border-l-destructive bg-card p-4"
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    <Badge tone="secondary">{r.target_type}</Badge>
                    <span className="flex items-center gap-1 rounded-full border-2 border-destructive/50 bg-destructive/10 px-2.5 py-0.5 font-vt323 text-[11px] uppercase tracking-wider text-destructive">
                      <Flag className="h-3 w-3" /> {r.count} report{r.count > 1 ? "s" : ""}
                    </span>
                    <span className="font-nunito text-xs text-muted-foreground">last {r.last_reported ? new Date(r.last_reported).toLocaleDateString() : ""}</span>
                  </div>
                  {c ? (
                    <>
                      <p className="font-fredoka text-sm font-semibold text-foreground">{c.title}</p>
                      <p className="mt-0.5 font-nunito text-xs text-muted-foreground">by {c.owner_name || "Unknown"}</p>
                    </>
                  ) : (
                    <p className="font-nunito text-sm italic text-muted-foreground">Content no longer exists (already deleted).</p>
                  )}
                  {r.reasons.length > 0 && (
                    <ul className="mt-2 space-y-1 rounded-lg border-2 border-dashed border-destructive/40 bg-destructive/5 p-2.5">
                      {r.reasons.map((x, i) => (
                        <li key={`${x.at}-${i}`} className="font-nunito text-xs text-foreground/80">
                          <span className="text-muted-foreground">{x.at ? new Date(x.at).toLocaleDateString() : ""}:</span> {x.reason}
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="mt-3 flex flex-wrap gap-2 border-t-2 border-dashed border-border pt-3">
                    {link && c && (
                      <a
                        href={link}
                        data-testid={`admin-report-view-${r.target_id}`}
                        className="btn-ghost-cozy flex items-center gap-1.5 px-2.5 py-1.5 text-xs"
                      >
                        <Eye className="h-3.5 w-3.5" /> View
                      </a>
                    )}
                    {archived ? (
                      <button
                        data-testid={`admin-report-reopen-${r.target_id}`}
                        disabled={busyReport === key}
                        onClick={() => reopenReports(r)}
                        className="flex items-center gap-1.5 rounded-lg border-2 border-border bg-card px-2.5 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground hover:bg-muted disabled:opacity-50"
                      >
                        {busyReport === key ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ArchiveRestore className="h-3.5 w-3.5" />} Reopen
                      </button>
                    ) : (
                      <button
                        data-testid={`admin-report-clear-${r.target_id}`}
                        disabled={busyReport === key}
                        onClick={() => clearReports(r)}
                        className="flex items-center gap-1.5 rounded-lg border-2 border-border bg-card px-2.5 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground hover:bg-muted disabled:opacity-50"
                      >
                        {busyReport === key ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ShieldCheck className="h-3.5 w-3.5" />} Clear reports
                      </button>
                    )}
                    {c && (
                      <button
                        data-testid={`admin-report-delete-${r.target_id}`}
                        disabled={busyReport === key}
                        onClick={() => deleteReported(r)}
                        className="flex items-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-2.5 py-1.5 font-fredoka text-xs font-semibold text-destructive hover:bg-destructive hover:text-destructive-foreground disabled:opacity-50"
                      >
                        {busyReport === key ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />} Delete content
                      </button>
                    )}
                  </div>
                </div>
              );
            })
          )}
          </div>
          <RecentComments />
        </div>
  );
}
