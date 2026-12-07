import { useEffect } from "react";
import { CalendarClock, Clock, Image as ImageIcon, PenLine } from "lucide-react";

// Lets the user choose a spot's date/time: now (default), from the uploaded
// photo's metadata, or hand-entered. Emits an ISO string (or null for "now").
// `source` is lifted to the parent so it survives re-renders and photo swaps.
function toLocalInputValue(iso) {
  // Convert an ISO string to the value a <input type="datetime-local"> expects
  // (local time, no seconds/zone): YYYY-MM-DDTHH:mm.
  const d = iso ? new Date(iso) : new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function SpotDateTime({ source, setSource, value, onChange, photoCapturedAt }) {
  // If the chosen source stops being valid (e.g. a photo without a date is
  // swapped in while "From photo" is active), fall back to "now".
  useEffect(() => {
    if (source === "photo" && !photoCapturedAt) {
      setSource("now");
      onChange(null);
    }
  }, [source, photoCapturedAt, setSource, onChange]);

  const pick = (next) => {
    setSource(next);
    if (next === "now") onChange(null);
    else if (next === "photo") onChange(photoCapturedAt || null);
    else onChange(new Date(toLocalInputValue(value)).toISOString()); // seed manual with current value/now
  };

  const OPTIONS = [
    { id: "now", label: "Now", Icon: Clock, disabled: false },
    { id: "photo", label: "From photo", Icon: ImageIcon, disabled: !photoCapturedAt },
    { id: "manual", label: "Enter myself", Icon: PenLine, disabled: false },
  ];

  return (
    <div data-testid="spot-datetime" className="card-cozy mt-5 p-4">
      <div className="flex items-center gap-2 font-fredoka text-base font-semibold text-foreground">
        <CalendarClock className="h-4 w-4 text-primary" /> Spot date &amp; time
        <span className="font-nunito text-sm font-normal text-muted-foreground">(optional)</span>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {OPTIONS.map(({ id, label, Icon, disabled }) => {
          const on = source === id;
          return (
            <button
              key={id}
              type="button"
              data-testid={`spot-datetime-${id}`}
              aria-pressed={on}
              disabled={disabled}
              title={disabled ? "The uploaded photo has no date in its metadata" : undefined}
              onClick={() => pick(id)}
              className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-nunito text-sm font-semibold transition-all duration-150 active:scale-95 disabled:cursor-not-allowed disabled:opacity-40 ${
                on ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:text-foreground"
              }`}
            >
              <Icon className="h-3.5 w-3.5" /> {label}
            </button>
          );
        })}
      </div>

      {source === "manual" && (
        <input
          type="datetime-local"
          data-testid="spot-datetime-input"
          value={toLocalInputValue(value)}
          max={toLocalInputValue(new Date().toISOString())}
          onChange={(e) => {
            const v = e.target.value;
            onChange(v ? new Date(v).toISOString() : null);
          }}
          className="mt-3 block w-full min-w-0 max-w-full box-border appearance-none rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-sm outline-none focus:border-primary"
        />
      )}

      {source === "photo" && photoCapturedAt && (
        <p data-testid="spot-datetime-photo-note" className="mt-3 font-nunito text-sm text-muted-foreground">
          Using the photo's date: {new Date(photoCapturedAt).toLocaleString()}
        </p>
      )}
    </div>
  );
}
