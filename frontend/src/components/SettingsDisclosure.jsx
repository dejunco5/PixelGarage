import { ChevronDown } from "lucide-react";

// Collapsible summary row shared by the Theme and Notifications settings.
export default function SettingsDisclosure({ testId, open, onToggle, leading, title, subtitle, subtitleTestId, closedLabel }) {
  return (
    <button
      type="button"
      data-testid={testId}
      aria-expanded={open}
      onClick={onToggle}
      className="tap-surface mb-4 flex w-full items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted/40 px-4 py-3 transition-colors hover:bg-muted sm:pl-12"
    >
      <div className="flex min-w-0 items-center gap-3">
        {leading}
        <div className="min-w-0 text-left">
          <p className="font-fredoka text-body font-semibold text-foreground">{title}</p>
          <p data-testid={subtitleTestId} className="truncate font-nunito text-detail text-muted-foreground">
            {subtitle}
          </p>
        </div>
      </div>
      <span className="flex shrink-0 items-center gap-1.5 font-fredoka text-detail font-semibold text-primary">
        {open ? "Done" : closedLabel}
        <ChevronDown className={`icon-md transition-transform duration-200 ${open ? "rotate-180" : ""}`} />
      </span>
    </button>
  );
}
