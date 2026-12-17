import { useTheme } from "@/context/ThemeContext";
import { useAuth } from "@/context/AuthContext";
import { AlertTriangle } from "lucide-react";

// Admin-only maintenance nudge shown when the holiday date tables are within
// a year of running out (backend `coverage.needs_refresh`). Invisible to
// everyone else and never blocks anything.
export default function HolidayTableReminder() {
  const { coverage } = useTheme();
  const { user } = useAuth();

  if (!user?.is_admin || !coverage?.needs_refresh) return null;

  return (
    <div
      data-testid="holiday-table-reminder"
      className="mb-6 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-warning/60 bg-warning/10 p-3 sm:p-4"
    >
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-warning/20 text-warning">
        <AlertTriangle className="icon-lg" />
      </span>
      <p className="flex-1 font-nunito text-body text-foreground">
        <b className="font-fredoka">Admin note:</b> the holiday date tables only cover through{" "}
        <b>{coverage.coverage_until}</b>. Extend <code className="rounded bg-muted px-1">_VARIABLE</code>{" "}
        in <code className="rounded bg-muted px-1">backend/holidays.py</code> with the next years'
        dates (Lunar New Year, Diwali, Eid, Holi, Mid-Autumn, Carnival) so seasonal themes keep firing.
      </p>
    </div>
  );
}
