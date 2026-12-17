import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { ChevronLeft, ChevronRight, AlertTriangle, CalendarDays, Globe, PartyPopper, Loader2 } from "lucide-react";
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

  if (loading) return <div className="flex h-40 items-center justify-center"><Loader2 className="icon-xl animate-spin text-muted-foreground" /></div>;
  return (
        <div data-testid="admin-holidays">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <button
                data-testid="admin-holidays-prev-year"
                onClick={() => setCalYear((y) => y - 1)}
                className="btn-ghost-cozy btn-icon-sm"
                aria-label="Previous year"
              >
                <ChevronLeft className="icon-md" />
              </button>
              <span data-testid="admin-holidays-year" className="min-w-[4rem] text-center font-data text-section text-foreground">
                {calYear}
              </span>
              <button
                data-testid="admin-holidays-next-year"
                onClick={() => setCalYear((y) => y + 1)}
                className="btn-ghost-cozy btn-icon-sm"
                aria-label="Next year"
              >
                <ChevronRight className="icon-md" />
              </button>
              {calYear !== new Date().getFullYear() && (
                <button
                  data-testid="admin-holidays-today"
                  onClick={() => setCalYear(new Date().getFullYear())}
                  className="btn-ghost-cozy btn-sm ml-1"
                >
                  This year
                </button>
              )}
            </div>
            <p className="font-nunito text-detail text-muted-foreground">
              Windows resolve from the season tables and refresh automatically each year.
            </p>
          </div>

          {holidayCal?.coverage?.needs_refresh && (
            <div
              data-testid="admin-holidays-coverage-warning"
              className="mb-5 flex items-start gap-3 rounded-xl border-2 border-success/50 bg-success/10 p-4"
            >
              <AlertTriangle className="mt-0.5 icon-lg shrink-0 text-success" />
              <p className="font-nunito text-body text-foreground">
                Variable-holiday date tables only cover through <strong>{holidayCal.coverage.coverage_until}</strong>.
                Extend <span className="font-data text-detail">backend/holidays.py</span> with the next years' dates
                (Lunar New Year, Diwali, Eid, Holi, Mid-Autumn, Carnival) to keep them accurate.
              </p>
            </div>
          )}

          <div data-testid="admin-holidays-list" className="flex flex-col gap-3">
            {!holidayCal?.holidays?.length ? (
              <p className="font-nunito text-body text-muted-foreground">No holidays to show.</p>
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
                      <span className="font-fredoka text-body font-bold text-foreground">{h.label}</span>
                      {isActive && (
                        <span
                          data-testid={`admin-holiday-active-${h.id}`}
                          className="flex items-center gap-1 rounded-full border-2 border-border bg-muted px-2.5 py-0.5 font-data text-fine text-foreground"
                        >
                          <PartyPopper className="icon-sm" /> Live now
                        </span>
                      )}
                      <Badge tone={h.type === "variable" ? "secondary" : "muted"}>{h.type}</Badge>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 font-nunito text-detail text-muted-foreground">
                      <span className="flex items-center gap-1.5 text-foreground">
                        <CalendarDays className="icon-sm text-muted-foreground" />
                        {h.known ? (
                          <span className="font-semibold">{h.start_label} – {h.end_label}</span>
                        ) : (
                          <span className="italic">Dates TBD — table needs refresh</span>
                        )}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Globe className="icon-sm" /> {h.region}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <PartyPopper className="icon-sm" /> {EFFECT_LABELS[h.effect] || h.effect}
                      </span>
                      <span className="rounded-md border border-border bg-muted/50 px-1.5 py-0.5 font-data text-fine">
                        Priority #{h.priority}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
          <p className="mt-4 font-nunito text-detail text-muted-foreground">
            When windows overlap, the theme with the lower priority number auto-applies for all users
            (badges are still awarded for every matching holiday).
          </p>
        </div>
  );
}
