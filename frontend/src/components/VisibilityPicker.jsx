import { Lock, Globe } from "lucide-react";

const ALL = {
  private: { label: "Private", Icon: Lock },
  public: { label: "Public", Icon: Globe },
};

// Segmented Private / Public choice. Private = hidden from listings, link still works.
export default function VisibilityPicker({ value, onChange, options = ["private", "public"], hints, testid = "visibility", disabled = false }) {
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
              className="pill-cozy justify-center"
            >
              <Icon className="icon-md" /> {label}
            </button>
          );
        })}
      </div>
      {hints?.[value] && <p className="font-nunito text-detail text-muted-foreground" data-testid={`${testid}-hint`}>{hints[value]}</p>}
    </div>
  );
}

export const EVENT_VISIBILITY_HINTS = {
  public: "Shown on the map and in the events list for everyone.",
  private: "Only people you send the link to can see it, RSVP or check in.",
};

export const VEHICLE_VISIBILITY_HINTS = {
  public: "Shown in the Community feed, map and leaderboards.",
  private: "Hidden from the Community, map and leaderboards — only people with the link can see it.",
};
