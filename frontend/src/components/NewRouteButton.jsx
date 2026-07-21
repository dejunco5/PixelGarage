import { useRef, useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Radio, MousePointerClick, Upload, ArrowRight, Plus } from "lucide-react";
import ResponsiveModal from "@/components/ResponsiveModal";
import { useAuth } from "@/context/AuthContext";
import { parseGpx } from "@/lib/routeUtils";
import { markScrollTop } from "@/lib/scrollIntent";

function OptionCard({ Icon, title, desc, onClick, testid }) {
  return (
    <button
      data-testid={testid}
      onClick={onClick}
      className="card-cozy group flex w-full items-center gap-4 p-4 text-left transition-transform duration-150 hover:-translate-y-0.5"
    >
      <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border-2 border-b-4 border-primary/40 bg-primary/10 text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
        <Icon className="h-6 w-6" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block font-fredoka text-base font-bold text-foreground">{title}</span>
        <span className="mt-0.5 block font-nunito text-sm text-muted-foreground">{desc}</span>
      </span>
      <ArrowRight className="h-5 w-5 shrink-0 text-primary transition-transform group-hover:translate-x-1" />
    </button>
  );
}

// Primary "New route" action + a picker of the three ways to add a route
// (record live, draw on map, import GPX). Lives in Garage → Routes tab.
export default function NewRouteButton({ autoOpen = false, className = "" }) {
  const navigate = useNavigate();
  const fileRef = useRef(null);
  const handledAuto = useRef(false);
  const { user, logout } = useAuth();
  const isGuest = user?.is_guest;
  const [open, setOpen] = useState(false);

  const goSignup = async () => {
    localStorage.setItem("pg-signup-intent", "1");
    await logout();
  };

  const start = () => {
    if (isGuest) {
      toast.info("Create a free account to record and save routes.");
      goSignup();
      return;
    }
    setOpen(true);
  };

  useEffect(() => {
    if (autoOpen && !handledAuto.current) {
      handledAuto.current = true;
      start();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoOpen]);

  const go = (mode) => {
    markScrollTop();
    setOpen(false);
    navigate(`/routes/new?mode=${mode}`);
  };

  const onGpx = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const points = parseGpx(text);
      if (points.length < 2) {
        toast.error("Couldn't find a track in that GPX file.");
        return;
      }
      markScrollTop();
      setOpen(false);
      navigate("/routes/new?mode=gpx", { state: { points } });
    } catch {
      toast.error("Failed to read the GPX file.");
    } finally {
      e.target.value = "";
    }
  };

  return (
    <>
      <button
        data-testid="new-route-btn"
        onClick={start}
        className={`btn-primary-cozy flex items-center gap-2 px-4 py-2.5 text-sm ${className}`}
      >
        <Plus className="h-4 w-4" /> New route
      </button>

      <ResponsiveModal
        open={open}
        onOpenChange={setOpen}
        testid="new-route-dialog"
        title="Add a route"
        description="Every route is saved with distance, time, and the weather you drove through."
      >
        <div className="flex flex-col gap-3 pt-1">
          <OptionCard
            testid="new-route-live"
            Icon={Radio}
            title="Record live"
            desc="Auto-track your GPS position while the app is open."
            onClick={() => go("live")}
          />
          <OptionCard
            testid="new-route-manual"
            Icon={MousePointerClick}
            title="Draw on map"
            desc="Tap points on the map to sketch out a route by hand."
            onClick={() => go("manual")}
          />
          <OptionCard
            testid="new-route-gpx"
            Icon={Upload}
            title="Import GPX"
            desc="Upload a recorded track from another app or device."
            onClick={() => fileRef.current?.click()}
          />
        </div>
      </ResponsiveModal>

      <input
        ref={fileRef}
        type="file"
        accept=".gpx,application/gpx+xml,text/xml"
        className="hidden"
        data-testid="gpx-file-input"
        onChange={onGpx}
      />
    </>
  );
}
