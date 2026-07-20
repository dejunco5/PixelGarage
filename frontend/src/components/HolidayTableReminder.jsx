import { useTheme } from "@/context/ThemeContext";
import { useAuth } from "@/context/AuthContext";
import { AlertTriangle } from "lucide-react";

// Founder-only maintenance nudge shown when the holiday date tables are within
// a year of running out (backend `coverage.needs_refresh`). Invisible to
// everyone else and never blocks anything.
export default function HolidayTableReminder() {
  const { coverage } = useTheme();
  const { user } = useAuth();

  if (!user?.is_admin || !coverage?.needs_refresh) return null;

  return (
    <div
      data-testid="holiday-table-reminder"
      className="mb-6 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-amber-500/60 bg-amber-500/10 p-3 sm:p-4"
    >
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-amber-500/20 text-amber-600 dark:text-amber-400">
        <AlertTriangle className="h-5 w-5" />
      </span>
      <p className="flex-1 font-nunito text-sm text-foreground">
        <b className="font-fredoka">Founder note:</b> the holiday date tables only cover through{" "}
        <b>{coverage.coverage_until}</b>. Extend <code className="rounded bg-muted px-1">_VARIABLE</code>{" "}
        in <code className="rounded bg-muted px-1">backend/holidays.py</code> with the next years'
        dates (Lunar New Year, Diwali, Eid, Holi, Mid-Autumn, Carnival) so seasonal themes keep firing.
      </p>
    </div>
  );
}
