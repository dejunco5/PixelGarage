import { useState } from "react";
import { Smartphone, Check, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { downloadWallpaper, vehicleFilename, vehicleTitle, WALLPAPER_SIZES } from "@/lib/download";
import {
  DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuCheckboxItem,
} from "@/components/ui/dropdown-menu";

const LABEL_KEY = "pg-wallpaper-label";
const getLabelPref = () => {
  try {
    const v = localStorage.getItem(LABEL_KEY);
    return v === null ? true : v === "true";
  } catch {
    return true;
  }
};

// Save-wallpaper control with a size picker (phone / tablet / desktop) and an
// optional make/model + PixelGarage label stamp.
export default function WallpaperSaveButton({ spriteUrl, item, className = "", testid = "save-wallpaper-btn" }) {
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [label, setLabel] = useState(getLabelPref);

  const setLabelPref = (v) => {
    setLabel(v);
    try { localStorage.setItem(LABEL_KEY, String(v)); } catch { /* ignore */ }
  };

  const pick = async (size) => {
    setBusy(true);
    const opts = label ? { title: vehicleTitle(item), mark: true } : {};
    const ok = await downloadWallpaper(spriteUrl, vehicleFilename(item, `wallpaper-${size.key}`, "png"), size, opts);
    setBusy(false);
    if (ok) {
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } else {
      toast.error("Couldn't make the wallpaper. Please try again.");
    }
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button type="button" data-testid={testid} disabled={busy} className={className}>
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : saved ? <Check className="h-4 w-4 text-green-600" /> : <Smartphone className="h-4 w-4" />}
          {saved ? "Saved ✓" : "Save Wallpaper"}
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="font-nunito">
        <DropdownMenuLabel className="font-fredoka">Wallpaper size</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {WALLPAPER_SIZES.map((size) => (
          <DropdownMenuItem
            key={size.key}
            data-testid={`wallpaper-size-${size.key}`}
            onSelect={() => pick(size)}
            className="flex items-center justify-between gap-6"
          >
            <span className="font-semibold">{size.label}</span>
            <span className="text-xs text-muted-foreground">{size.sub}</span>
          </DropdownMenuItem>
        ))}
        <DropdownMenuSeparator />
        <DropdownMenuCheckboxItem
          data-testid="wallpaper-label-toggle"
          checked={label}
          onCheckedChange={setLabelPref}
          onSelect={(e) => e.preventDefault()}
        >
          Stamp name &amp; PixelGarage mark
        </DropdownMenuCheckboxItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
