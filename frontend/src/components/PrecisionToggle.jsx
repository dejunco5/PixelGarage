import { MapPin, EyeOff } from "lucide-react";

// Shared exact/approx location precision control (used by scans + events).
// Renders a helper label, an Exact/Approx pill toggle, and an explanatory line.
export default function PrecisionToggle({
  precision,
  setPrecision,
  label = "How precise should the public location be?",
  exactHelp = "The exact pin and address are shown to everyone.",
  fuzzyHelp = "Only an approximate area is shared — the exact address stays private.",
  exactTestId = "precision-exact",
  fuzzyTestId = "precision-obscured",
}) {
  const btn = (val, Icon, text, testId) => (
    <button
      type="button"
      data-testid={testId}
      onClick={() => setPrecision(val)}
      className={`pill-cozy${precision === val ? " is-on" : ""}`}
    >
      <Icon className="icon-sm" /> {text}
    </button>
  );

  return (
    <div className="flex flex-col gap-1.5">
      <span className="font-nunito text-detail text-muted-foreground">{label}</span>
      <div className="inline-flex w-fit gap-1 rounded-xl border-2 border-border bg-card p-1">
        {btn("exact", MapPin, "Exact", exactTestId)}
        {btn("obscured", EyeOff, "Approximate", fuzzyTestId)}
      </div>
      <span className="font-nunito text-detail text-muted-foreground">
        {precision === "obscured" ? fuzzyHelp : exactHelp}
      </span>
    </div>
  );
}
