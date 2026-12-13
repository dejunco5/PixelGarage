import { EyeOff, Lock, Globe } from "lucide-react";

const ALL = {
  private: { label: "Private", Icon: EyeOff },
  unlisted: { label: "Unlisted", Icon: Lock },
  public: { label: "Public", Icon: Globe },
};

// Segmented Public / Unlisted / Private choice, styled like the route save dialog.
export default function VisibilityPicker({ value, onChange, options = ["private", "unlisted", "public"], hints, testid = "visibility", disabled = false }) {
  return (
    <div className="space-y-1.5" data-testid={testid}>
      <div className={`grid gap-2 ${options.length === 3 ? "grid-cols-3" : "grid-cols-2"}`}>
        {options.map((id) => {
          const { label, Icon } = ALL[id];
          const on = value === id;
          return (
            <button
              key={id}
              type="button"
              disabled={disabled}
              data-testid={`${testid}-${id}`}
              aria-pressed={on}
              onClick={() => onChange(id)}
              className={`flex flex-col items-center justify-center gap-1 rounded-xl border-2 px-2 py-2.5 font-fredoka text-xs font-semibold transition-colors disabled:opacity-50 ${
                on ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
              }`}
            >
              <Icon className="h-4 w-4" /> {label}
            </button>
          );
        })}
      </div>
      {hints?.[value] && <p className="font-nunito text-xs text-muted-foreground" data-testid={`${testid}-hint`}>{hints[value]}</p>}
    </div>
  );
}

export const VEHICLE_VISIBILITY_HINTS = {
  public: "Shown in the Community feed, map and leaderboards.",
  unlisted: "Hidden from the Community — only people with the link can see it.",
  private: "Only you can see it. It still counts toward your badges and XP.",
};
