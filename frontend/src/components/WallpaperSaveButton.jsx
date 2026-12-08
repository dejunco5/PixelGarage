import { useState } from "react";
import { Smartphone, Check, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { downloadWallpaper, vehicleFilename, WALLPAPER_SIZES } from "@/lib/download";
import {
  DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";

// Save-wallpaper control with a size picker (phone / tablet / desktop).
// `className` styles the trigger so it blends with each surface.
export default function WallpaperSaveButton({ spriteUrl, item, className = "", testid = "save-wallpaper-btn" }) {
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  const pick = async (size) => {
    setBusy(true);
    const ok = await downloadWallpaper(spriteUrl, vehicleFilename(item, `wallpaper-${size.key}`, "png"), size);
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
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
