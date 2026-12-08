import { Wand2 } from "lucide-react";
import { Switch } from "@/components/ui/switch";

// Per-scan choice: draw a piece of artwork now, or just identify + save the photo.
export default function SpriteToggle({ checked, onChange, locked = false }) {
  const on = checked && !locked;
  return (
    <div data-testid="sprite-toggle" className="mt-6 flex items-center justify-between gap-4 rounded-2xl border-2 border-b-4 border-border bg-card p-4">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Wand2 className="h-4 w-4" />
        </span>
        <div>
          <p className="font-fredoka text-sm font-semibold text-foreground">Make a piece of artwork</p>
          <p data-testid="sprite-toggle-hint" className="font-nunito text-xs text-muted-foreground">
            {locked
              ? "Artwork needs billing on your Google key. This scan will identify and save the photo."
              : on
                ? "Draws artwork from your photo. Uses an extra AI image call."
                : "Off: just identifies & saves the photo. You can make the artwork later from your garage."}
          </p>
        </div>
      </div>
      <Switch data-testid="sprite-toggle-switch" checked={on} disabled={locked} onCheckedChange={onChange} aria-label="Make a piece of artwork" />
    </div>
  );
}
