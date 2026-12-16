import { Aperture, Pencil } from "lucide-react";

const OPTIONS = [
  { id: "scan", Icon: Aperture, title: "Scan with AI", body: "AI identifies it, and can draw a piece of artwork. Uses your Gemini key." },
  { id: "manual", Icon: Pencil, title: "Enter details myself", body: "Type the make and model yourself. No AI key needed." },
];

// After the photo: choose AI scan or hand-entered details.
export default function CaptureModeChooser({ value, onChange }) {
  return (
    <div data-testid="capture-mode-chooser" className="mt-6 grid gap-3 sm:grid-cols-2">
      {OPTIONS.map(({ id, Icon, title, body }) => {
        const on = value === id;
        return (
          <button
            key={id}
            type="button"
            data-testid={`capture-mode-${id}`}
            aria-pressed={on}
            onClick={() => onChange(id)}
            className={`tap-surface flex items-start gap-3 rounded-2xl border-2 border-b-4 p-4 text-left transition-colors ${on ? "border-primary bg-primary/10" : "border-border bg-card hover:bg-muted/50"}`}
          >
            <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${on ? "bg-primary text-primary-foreground" : "bg-primary/15 text-primary"}`}>
              <Icon className="icon-md" />
            </span>
            <span>
              <span className="block font-fredoka text-body font-semibold text-foreground">{title}</span>
              <span className="block font-nunito text-detail text-muted-foreground">{body}</span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
