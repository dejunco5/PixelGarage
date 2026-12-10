import { useState, useEffect } from "react";
import { createPortal } from "react-dom";
import { toast } from "sonner";
import { Loader2, Globe, Lock, EyeOff, Save, X } from "lucide-react";
import api, { formatApiError, moderationReject } from "@/lib/api";
import { FieldError } from "@/components/FieldError";
import { pathDistanceKm, formatDistance, formatDuration } from "@/lib/routeUtils";
import { announceBadges, announceLevelUp } from "@/lib/badges";
import { announceQuests } from "@/lib/quests";
import { RouteTagSelector } from "@/components/RouteTags";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import {
  Select, SelectTrigger, SelectValue, SelectContent, SelectItem,
} from "@/components/ui/select";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription,
} from "@/components/ui/drawer";

// Mobile gets a bottom sheet, desktop keeps the centered dialog.
function useIsMobile(breakpoint = 768) {
  const [mobile, setMobile] = useState(
    typeof window !== "undefined" ? window.innerWidth < breakpoint : false
  );
  useEffect(() => {
    const mq = window.matchMedia(`(max-width: ${breakpoint - 1}px)`);
    const on = () => setMobile(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, [breakpoint]);
  return mobile;
}

export default function RouteSaveDialog({ open, onOpenChange, points, durationSec, source }) {
  const { openRoute } = useRouteDrawer();
  const isMobile = useIsMobile();
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [vehicleId, setVehicleId] = useState("none");
  const [visibility, setVisibility] = useState("private");
  const [tags, setTags] = useState([]);
  const [drivenAt, setDrivenAt] = useState(() => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  });
  const [drivenTime, setDrivenTime] = useState(() => {
    const d = new Date();
    return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
  });
  const [vehicles, setVehicles] = useState([]);
  const [saving, setSaving] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const clearErr = (f) => setFieldErrors((p) => (p[f] ? { ...p, [f]: undefined } : p));

  useEffect(() => {
    if (open) {
      api.get("/garage").then(({ data }) => setVehicles(data)).catch(() => {});
    }
  }, [open]);

  // Lock background scroll while open on desktop (the drawer handles this itself).
  useEffect(() => {
    if (!open || isMobile) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [open, isMobile]);

  // Keyboard equivalent of the desktop backdrop's click-to-dismiss (below) —
  // mobile uses the Drawer component, which already handles Escape itself.
  useEffect(() => {
    if (!open || isMobile) return undefined;
    const onKeyDown = (e) => {
      if (e.key === "Escape" && !saving) onOpenChange(false);
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, isMobile, saving, onOpenChange]);

  const distance = pathDistanceKm(points || []);

  const submit = async () => {
    if (!name.trim()) {
      toast.error("Give your route a name");
      return;
    }
    setSaving(true);
    setFieldErrors({});
    try {
      const payload = {
        name: name.trim(),
        description: desc.trim() || null,
        points,
        duration_sec: durationSec ?? null,
        source,
        visibility,
        tags,
        driven_at: new Date(`${drivenAt}T12:00:00Z`).toISOString(),
        driven_local_hour: parseInt((drivenTime || "12:00").split(":")[0], 10),
      };
      if (vehicleId !== "none") payload.vehicle_id = vehicleId;
      const { data } = await api.post("/routes", payload);
      toast.success("Route saved to your Garage");
      announceBadges(data.new_badges);
      announceQuests(data.completed_quests, data.quest_streak_milestone);
      announceLevelUp(data.level_up);
      onOpenChange(false);
      openRoute(data.id);
    } catch (e) {
      const m = moderationReject(e);
      if (m) setFieldErrors({ [m.field]: m.message });
      else toast.error(formatApiError(e.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };

  const subtitle = `${formatDistance(distance)}${
    durationSec != null ? ` · ${formatDuration(durationSec)}` : ""
  } · ${points?.length || 0} points`;

  const formFields = (
    <div className="space-y-4">
      <div className="space-y-1.5">
        <Label htmlFor="route-name" className="font-fredoka">Route name</Label>
        <Input
          id="route-name"
          data-testid="route-name-input"
          value={name}
          maxLength={80}
          onChange={(e) => { setName(e.target.value); clearErr("name"); }}
          placeholder="Sunday coastal cruise"
          className="w-full min-w-0"
        />
        <FieldError testid="route-name-error" message={fieldErrors.name} appeal={{ field: "name", text: name, context: "Route name" }} />
      </div>

      <div className="space-y-1.5">
        <Label htmlFor="route-desc" className="font-fredoka">Notes (optional)</Label>
        <Textarea
          id="route-desc"
          data-testid="route-desc-input"
          value={desc}
          maxLength={500}
          onChange={(e) => { setDesc(e.target.value); clearErr("description"); }}
          placeholder="What made this drive special? Add notes about the scenery, the stops, the company…"
          rows={3}
          className="w-full min-w-0"
        />
        <FieldError testid="route-desc-error" message={fieldErrors.description} appeal={{ field: "description", text: desc, context: "Route notes" }} />
        <p className="font-nunito text-xs text-muted-foreground">
          Route notes are shown to anyone who can see this route (when shared or public).
        </p>
      </div>

      <div className="space-y-1.5">
        <Label className="font-fredoka">Vibe tags (optional)</Label>
        <RouteTagSelector value={tags} onChange={setTags} />
      </div>

      <div className="space-y-1.5">
        <Label className="font-fredoka">Date driven</Label>
        <Input
          type="date"
          data-testid="route-date-input"
          value={drivenAt}
          onChange={(e) => setDrivenAt(e.target.value)}
          className="w-full min-w-0 appearance-none"
          style={{ WebkitAppearance: "none", appearance: "none", boxSizing: "border-box" }}
        />
      </div>

      <div className="space-y-1.5">
        <Label className="font-fredoka">Time started</Label>
        <Input
          type="time"
          data-testid="route-time-input"
          value={drivenTime}
          onChange={(e) => setDrivenTime(e.target.value)}
          className="w-full min-w-0 appearance-none"
          style={{ WebkitAppearance: "none", appearance: "none", boxSizing: "border-box" }}
        />
      </div>

      <div className="space-y-1.5">
        <Label className="font-fredoka">Vehicle</Label>
        <Select value={vehicleId} onValueChange={setVehicleId}>
          <SelectTrigger data-testid="route-vehicle-select" className="w-full min-w-0">
            <SelectValue placeholder="None" />
          </SelectTrigger>
          <SelectContent className="z-[120] max-h-56">
            <SelectItem value="none">No vehicle</SelectItem>
            {vehicles.map((v) => (
              <SelectItem key={v.id} value={v.id}>
                {v.make} {v.model}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-1.5">
        <Label className="font-fredoka">Visibility</Label>
        <div className="grid grid-cols-3 gap-2">
          <button
            type="button"
            data-testid="route-vis-private"
            onClick={() => setVisibility("private")}
            className={`flex flex-col items-center justify-center gap-1 rounded-xl border-2 px-2 py-2.5 font-fredoka text-xs font-semibold transition-colors ${
              visibility === "private"
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <EyeOff className="h-4 w-4" /> Private
          </button>
          <button
            type="button"
            data-testid="route-vis-unlisted"
            onClick={() => setVisibility("unlisted")}
            className={`flex flex-col items-center justify-center gap-1 rounded-xl border-2 px-2 py-2.5 font-fredoka text-xs font-semibold transition-colors ${
              visibility === "unlisted"
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <Lock className="h-4 w-4" /> Unlisted
          </button>
          <button
            type="button"
            data-testid="route-vis-public"
            onClick={() => setVisibility("public")}
            className={`flex flex-col items-center justify-center gap-1 rounded-xl border-2 px-2 py-2.5 font-fredoka text-xs font-semibold transition-colors ${
              visibility === "public"
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <Globe className="h-4 w-4" /> Public
          </button>
        </div>
        <p className="font-nunito text-xs text-muted-foreground">
          {visibility === "public"
            ? "Anyone can find this in the Explore feed."
            : visibility === "unlisted"
            ? "Only people with the link can view this route."
            : "Only you can see this route. Its map and notes stay private."}
        </p>
      </div>
    </div>
  );

  const footer = (
    <div
      className="flex gap-2 border-t-2 border-border p-4 sm:p-5"
      style={{ paddingBottom: "max(env(safe-area-inset-bottom), 1rem)" }}
    >
      <button
        data-testid="route-save-cancel"
        onClick={() => !saving && onOpenChange(false)}
        className="rounded-xl border-2 border-b-4 border-border bg-card px-5 py-2.5 font-fredoka font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
      >
        Cancel
      </button>
      <button
        data-testid="route-save-submit"
        onClick={submit}
        disabled={saving}
        className="btn-primary-cozy flex flex-1 items-center justify-center gap-2 px-5 py-2.5 disabled:opacity-60"
      >
        {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
        Save route
      </button>
    </div>
  );

  // ---- Mobile: bottom sheet ----
  if (isMobile) {
    return (
      <Drawer open={open} onOpenChange={(o) => !saving && onOpenChange(o)}>
        <DrawerContent data-no-ptr data-testid="route-save-dialog" className="max-h-[92dvh] font-nunito">
          <DrawerHeader className="px-4 pb-2 pt-0 text-left">
            <DrawerTitle className="font-fredoka text-2xl font-bold text-foreground">
              Save route
            </DrawerTitle>
            <DrawerDescription className="font-nunito text-sm text-muted-foreground">
              {subtitle}
            </DrawerDescription>
          </DrawerHeader>
          <div data-no-ptr className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pb-4">{formFields}</div>
          {footer}
        </DrawerContent>
      </Drawer>
    );
  }

  // ---- Desktop: centered dialog ----
  if (!open) return null;

  return createPortal(
    // Click-outside-to-dismiss backdrop; Escape (above) is the keyboard
    // equivalent — an invisible full-screen overlay shouldn't be a tab stop
    // (jsx-a11y/no-static-element-interactions disabled for this file in
    // eslint.config.js).
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm"
      onMouseDown={() => !saving && onOpenChange(false)}
    >
      {/* Stops clicks inside the dialog from bubbling to the backdrop above. */}
      <div
        data-testid="route-save-dialog"
        onMouseDown={(e) => e.stopPropagation()}
        className="flex max-h-[90vh] w-full max-w-md flex-col rounded-2xl border-2 border-border bg-card font-nunito"
      >
        {/* Sticky header */}
        <div className="flex items-start justify-between gap-3 border-b-2 border-border p-5">
          <div className="min-w-0">
            <h2 className="font-fredoka text-2xl font-bold text-foreground">Save route</h2>
            <p className="font-nunito text-sm text-muted-foreground">{subtitle}</p>
          </div>
          <button
            data-testid="route-save-close"
            onClick={() => !saving && onOpenChange(false)}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border-2 border-border bg-card text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
            aria-label="Close"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Scrollable body */}
        <div className="flex-1 overflow-y-auto overscroll-contain p-5">{formFields}</div>

        {/* Sticky footer */}
        {footer}
      </div>
    </div>,
    document.body,
  );
}
