import { MapPin, EyeOff } from "lucide-react";

// Shared exact/fuzzy location precision control (used by scans + events).
// Renders a helper label, an Exact/Fuzzy pill toggle, and an explanatory line.
export default function PrecisionToggle({
  precision,
  setPrecision,
  label = "How precise should the public location be?",
  exactHelp = "The exact pin and address are shown to everyone.",
  fuzzyHelp = "Only an approximate area (~500 m) is shared — the exact address stays private.",
  exactTestId = "precision-exact",
  fuzzyTestId = "precision-obscured",
}) {
  const btn = (val, Icon, text, testId) => (
    <button
      type="button"
      data-testid={testId}
      onClick={() => setPrecision(val)}
      className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
        precision === val ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
      }`}
    >
      <Icon className="h-3.5 w-3.5" /> {text}
    </button>
  );

  return (
    <div className="flex flex-col gap-1.5">
      <span className="font-nunito text-xs text-muted-foreground">{label}</span>
      <div className="inline-flex w-fit gap-1 rounded-xl border-2 border-border bg-card p-1">
        {btn("exact", MapPin, "Exact", exactTestId)}
        {btn("obscured", EyeOff, "Fuzzy", fuzzyTestId)}
      </div>
      <span className="font-nunito text-xs text-muted-foreground">
        {precision === "obscured" ? fuzzyHelp : exactHelp}
      </span>
    </div>
  );
}
