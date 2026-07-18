import { useRef } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Route as RouteIcon, Radio, MousePointerClick, Upload, ArrowRight, Lock, UserPlus } from "lucide-react";
import AdSlot from "@/components/AdSlot";
import DailyQuests from "@/components/DailyQuests";
import { useAuth } from "@/context/AuthContext";
import { parseGpx } from "@/lib/routeUtils";
import { markScrollTop } from "@/lib/scrollIntent";

function OptionCard({ Icon, title, desc, onClick, testid }) {
  return (
    <button
      data-testid={testid}
      onClick={onClick}
      className="card-cozy group flex flex-col gap-4 p-7 text-left transition-transform duration-150 hover:-translate-y-1"
    >
      <span className="flex h-14 w-14 items-center justify-center rounded-2xl border-2 border-b-4 border-primary/40 bg-primary/10 text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
        <Icon className="h-7 w-7" />
      </span>
      <div>
        <h2 className="font-fredoka text-xl font-bold text-foreground">{title}</h2>
        <p className="mt-1 font-nunito text-sm text-muted-foreground">{desc}</p>
      </div>
      <span className="mt-auto flex items-center gap-2 font-fredoka text-sm font-semibold text-primary">
        Start
        <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
      </span>
    </button>
  );
}

export default function RoutesPage() {
  const navigate = useNavigate();
  const fileRef = useRef(null);
  const { user, logout } = useAuth();
  const isGuest = user?.is_guest;

  const goSignup = async () => {
    localStorage.setItem("pg-signup-intent", "1");
    await logout();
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
      navigate("/routes/new?mode=gpx", { state: { points } });
    } catch {
      toast.error("Failed to read the GPX file.");
    } finally {
      e.target.value = "";
    }
  };

  return (
    <div data-testid="routes-page">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <RouteIcon className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Routes
        </h1>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Log the drives worth remembering. Record live as you roll, sketch a path on the map, or import
        a GPX — each route is saved with distance, time, and the weather you drove through. Find your
        saved routes in your Garage, the Community feed, and on the Map.
      </p>

      <DailyQuests className="mb-8" only="route" />

      {isGuest ? (
        <div
          data-testid="routes-demo-tile"
          className="card-cozy flex flex-col items-center gap-4 p-10 text-center"
        >
          <span className="flex h-14 w-14 items-center justify-center rounded-2xl border-2 border-b-4 border-primary/40 bg-primary/10 text-primary">
            <Lock className="h-7 w-7" />
          </span>
          <div>
            <h2 className="font-fredoka text-xl font-bold text-foreground">
              Recording routes is a sign-up feature
            </h2>
            <p className="mx-auto mt-2 max-w-md font-nunito text-sm text-muted-foreground">
              Create a free account to record live drives, sketch routes on the map, and import GPX
              tracks — each one saved to your Garage with distance, time, and weather.
            </p>
          </div>
          <button
            data-testid="routes-demo-signup-btn"
            onClick={goSignup}
            className="btn-primary-cozy mt-1 flex items-center gap-2 px-6 py-3"
          >
            <UserPlus className="h-4 w-4" /> Create free account
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-3">
          <OptionCard
            testid="new-route-live"
            Icon={Radio}
            title="Record live"
            desc="Auto-track your GPS position while the app is open — perfect for a fresh drive."
            onClick={() => { markScrollTop(); navigate("/routes/new?mode=live"); }}
          />
          <OptionCard
            testid="new-route-manual"
            Icon={MousePointerClick}
            title="Draw on map"
            desc="Tap points on the map to sketch out a route by hand."
            onClick={() => { markScrollTop(); navigate("/routes/new?mode=manual"); }}
          />
          <OptionCard
            testid="new-route-gpx"
            Icon={Upload}
            title="Import GPX"
            desc="Upload a recorded track exported from another app or device."
            onClick={() => fileRef.current?.click()}
          />
        </div>
      )}
      <input
        ref={fileRef}
        type="file"
        accept=".gpx,application/gpx+xml,text/xml"
        className="hidden"
        data-testid="gpx-file-input"
        onChange={onGpx}
      />

      <AdSlot slot="" testid="ad-routes-bottom" className="mt-10" />
    </div>
  );
}
