import { useState, useEffect } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Loader2, Globe, Lock, Save, X } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { pathDistanceKm, formatDistance, formatDuration } from "@/lib/routeUtils";
import { announceBadges } from "@/lib/badges";
import { announceQuests } from "@/lib/quests";
import { RouteTagSelector } from "@/components/RouteTags";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import {
  Select, SelectTrigger, SelectValue, SelectContent, SelectItem,
} from "@/components/ui/select";

export default function RouteSaveDialog({ open, onOpenChange, points, durationSec, source }) {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [vehicleId, setVehicleId] = useState("none");
  const [visibility, setVisibility] = useState("unlisted");
  const [tags, setTags] = useState([]);
  const [drivenAt, setDrivenAt] = useState(() => new Date().toISOString().slice(0, 10));
  const [vehicles, setVehicles] = useState([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (open) {
      api.get("/garage").then(({ data }) => setVehicles(data)).catch(() => {});
    }
  }, [open]);

  // Lock background scroll while open.
  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [open]);

  const distance = pathDistanceKm(points || []);

  const submit = async () => {
    if (!name.trim()) {
      toast.error("Give your route a name");
      return;
    }
    setSaving(true);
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
      };
      if (vehicleId !== "none") payload.vehicle_id = vehicleId;
      const { data } = await api.post("/routes", payload);
      toast.success("Route saved to your Garage");
      announceBadges(data.new_badges);
      announceQuests(data.completed_quests);
      onOpenChange(false);
      navigate(`/routes/${data.id}`);
    } catch (e) {
      toast.error(formatApiError(e.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };

  if (!open) return null;

  return createPortal(
    <div
      className="fixed inset-0 z-[100] flex items-stretch justify-center bg-black/50 backdrop-blur-sm sm:items-center sm:p-4"
      onMouseDown={() => !saving && onOpenChange(false)}
    >
      <div
        data-testid="route-save-dialog"
        onMouseDown={(e) => e.stopPropagation()}
        className="flex h-[100dvh] w-full flex-col bg-card font-nunito sm:h-auto sm:max-h-[90vh] sm:max-w-md sm:rounded-2xl sm:border-2 sm:border-border"
      >
        {/* Sticky header */}
        <div className="flex items-start justify-between gap-3 border-b-2 border-border p-4 sm:p-5">
          <div className="min-w-0">
            <h2 className="font-fredoka text-2xl font-bold text-foreground">Save route</h2>
            <p className="font-nunito text-sm text-muted-foreground">
              {formatDistance(distance)}
              {durationSec != null && ` · ${formatDuration(durationSec)}`}
              {` · ${points?.length || 0} points`}
            </p>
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
        <div className="flex-1 space-y-4 overflow-y-auto overscroll-contain p-4 sm:p-5">
          <div className="space-y-1.5">
            <Label htmlFor="route-name" className="font-fredoka">Route name</Label>
            <Input
              id="route-name"
              data-testid="route-name-input"
              value={name}
              maxLength={80}
              onChange={(e) => setName(e.target.value)}
              placeholder="Sunday coastal cruise"
              className="w-full min-w-0"
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="route-desc" className="font-fredoka">Notes (optional)</Label>
            <Textarea
              id="route-desc"
              data-testid="route-desc-input"
              value={desc}
              maxLength={500}
              onChange={(e) => setDesc(e.target.value)}
              placeholder="What made this drive special? Add notes about the scenery, the stops, the company…"
              rows={3}
              className="w-full min-w-0"
            />
          </div>

          <div className="space-y-1.5">
            <Label className="font-fredoka">Vibe tags (optional)</Label>
            <RouteTagSelector value={tags} onChange={setTags} />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 sm:gap-3">
            <div className="min-w-0 space-y-1.5">
              <Label className="font-fredoka">Date driven</Label>
              <Input
                type="date"
                data-testid="route-date-input"
                value={drivenAt}
                onChange={(e) => setDrivenAt(e.target.value)}
                className="w-full min-w-0"
              />
            </div>
            <div className="min-w-0 space-y-1.5">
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
          </div>

          <div className="space-y-1.5">
            <Label className="font-fredoka">Visibility</Label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                data-testid="route-vis-unlisted"
                onClick={() => setVisibility("unlisted")}
                className={`flex items-center justify-center gap-2 rounded-xl border-2 px-3 py-2.5 font-fredoka text-sm font-semibold transition-colors ${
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
                className={`flex items-center justify-center gap-2 rounded-xl border-2 px-3 py-2.5 font-fredoka text-sm font-semibold transition-colors ${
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
                : "Only people with the link can view this route."}
            </p>
          </div>
        </div>

        {/* Sticky footer */}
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
      </div>
    </div>,
    document.body,
  );
}
