import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { ChevronLeft, ChevronRight, AlertTriangle, CalendarDays, Globe, Sparkles, Loader2 } from "lucide-react";
import api from "@/lib/api";
import { Badge, EFFECT_LABELS } from "./shared";

export default function HolidaysTab() {
  const [holidayCal, setHolidayCal] = useState(null);
  const [calYear, setCalYear] = useState(new Date().getFullYear());
  const [loading, setLoading] = useState(false);

  const loadHolidayCal = useCallback(async (year) => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/holiday-calendar?year=${year}`);
      setHolidayCal(data);
    } catch {
      toast.error("Couldn't load the holiday calendar.");
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { loadHolidayCal(calYear); }, [calYear, loadHolidayCal]);

  if (loading) return <div className="flex h-40 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>;
  return (
        <div data-testid="admin-holidays">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <button
                data-testid="admin-holidays-prev-year"
                onClick={() => setCalYear((y) => y - 1)}
                className="flex h-9 w-9 items-center justify-center rounded-lg border-2 border-border bg-card text-muted-foreground hover:bg-muted"
                aria-label="Previous year"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span data-testid="admin-holidays-year" className="min-w-[4rem] text-center font-fredoka text-xl font-bold text-foreground">
                {calYear}
              </span>
              <button
                data-testid="admin-holidays-next-year"
                onClick={() => setCalYear((y) => y + 1)}
                className="flex h-9 w-9 items-center justify-center rounded-lg border-2 border-border bg-card text-muted-foreground hover:bg-muted"
                aria-label="Next year"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
              {calYear !== new Date().getFullYear() && (
                <button
                  data-testid="admin-holidays-today"
                  onClick={() => setCalYear(new Date().getFullYear())}
                  className="ml-1 rounded-lg border-2 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground hover:bg-muted"
                >
                  This year
                </button>
              )}
            </div>
            <p className="font-nunito text-xs text-muted-foreground">
              Windows resolve from the season tables and refresh automatically each year.
            </p>
          </div>

          {holidayCal?.coverage?.needs_refresh && (
            <div
              data-testid="admin-holidays-coverage-warning"
              className="mb-5 flex items-start gap-3 rounded-xl border-2 border-secondary/50 bg-secondary/10 p-4"
            >
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-secondary" />
              <p className="font-nunito text-sm text-foreground">
                Variable-holiday date tables only cover through <strong>{holidayCal.coverage.coverage_until}</strong>.
                Extend <span className="font-mono text-xs">backend/holidays.py</span> with the next years' dates
                (Lunar New Year, Diwali, Eid, Holi, Mid-Autumn, Carnival) to keep them accurate.
              </p>
            </div>
          )}

          <div data-testid="admin-holidays-list" className="flex flex-col gap-3">
            {!holidayCal?.holidays?.length ? (
              <p className="font-nunito text-sm text-muted-foreground">No holidays to show.</p>
            ) : (
              holidayCal.holidays.map((h) => {
                const isActive = h.id === holidayCal.active_id;
                return (
                  <div
                    key={h.id}
                    data-testid={`admin-holiday-${h.id}`}
                    className={`rounded-xl border-2 bg-card p-4 ${isActive ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-fredoka text-sm font-bold text-foreground">{h.label}</span>
                      {isActive && (
                        <span
                          data-testid={`admin-holiday-active-${h.id}`}
                          className="flex items-center gap-1 rounded-full border-2 border-primary/50 bg-primary/10 px-2.5 py-0.5 font-vt323 text-[11px] uppercase tracking-wider text-primary"
                        >
                          <Sparkles className="h-3 w-3" /> Live now
                        </span>
                      )}
                      <Badge tone={h.type === "variable" ? "secondary" : "muted"}>{h.type}</Badge>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 font-nunito text-xs text-muted-foreground">
                      <span className="flex items-center gap-1.5 text-foreground">
                        <CalendarDays className="h-3.5 w-3.5 text-primary" />
                        {h.known ? (
                          <span className="font-semibold">{h.start_label} – {h.end_label}</span>
                        ) : (
                          <span className="italic">Dates TBD — table needs refresh</span>
                        )}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Globe className="h-3.5 w-3.5" /> {h.region}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Sparkles className="h-3.5 w-3.5" /> {EFFECT_LABELS[h.effect] || h.effect}
                      </span>
                      <span className="rounded-md border border-border bg-muted/50 px-1.5 py-0.5 font-mono text-[11px]">
                        priority #{h.priority}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
          <p className="mt-4 font-nunito text-xs text-muted-foreground">
            When windows overlap, the theme with the lower priority number auto-applies for all users
            (badges are still awarded for every matching holiday).
          </p>
        </div>
  );
}
