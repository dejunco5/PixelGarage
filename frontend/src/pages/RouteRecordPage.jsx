import { useState, useEffect, useRef, useMemo } from "react";
import { useSearchParams, useLocation, useNavigate, Link } from "react-router-dom";
import { toast } from "sonner";
import {
  Play, Pause, Square, Undo2, Trash2, Radio, MousePointerClick,
  Upload, MapPin, Clock, Route as RouteIcon, ArrowLeft, AlertTriangle,
} from "lucide-react";
import api from "@/lib/api";
import RouteMap from "@/components/RouteMap";
import RouteSaveDialog from "@/components/RouteSaveDialog";
import { useSettings } from "@/context/SettingsContext";
import { haversineKm, pathDistanceKm, formatDistance, formatDuration } from "@/lib/routeUtils";

export default function RouteRecordPage() {
  const [params] = useSearchParams();
  const mode = params.get("mode") || "live"; // live | manual | gpx
  const { state } = useLocation();
  const navigate = useNavigate();
  const { settings } = useSettings();

  const [points, setPoints] = useState(mode === "gpx" ? state?.points || [] : []);
  const [center, setCenter] = useState([20, 0]);
  const [zoom, setZoom] = useState(3);
  const [recording, setRecording] = useState(false);
  const [paused, setPaused] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [saveOpen, setSaveOpen] = useState(false);
  const [geoError, setGeoError] = useState(null);

  const watchRef = useRef(null);
  const timerRef = useRef(null);
  const lastRef = useRef(null);
  const wakeLockRef = useRef(null);

  const distance = useMemo(() => pathDistanceKm(points), [points]);

  const stopEverything = () => {
    if (watchRef.current != null) {
      navigator.geolocation.clearWatch(watchRef.current);
      watchRef.current = null;
    }
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  // Redirect if GPX arrived without a valid track.
  useEffect(() => {
    if (mode === "gpx" && (!state?.points || state.points.length < 2)) {
      toast.error("No valid track found in that GPX file.");
      navigate("/routes", { replace: true });
    }
  }, []); // eslint-disable-line

  // Best-effort initial centering for live/manual modes.
  useEffect(() => {
    if (mode === "gpx" || !navigator.geolocation || !settings.locationEnabled) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCenter([pos.coords.latitude, pos.coords.longitude]);
        setZoom(15);
      },
      () => {},
      { enableHighAccuracy: true, timeout: 8000 }
    );
    // Center once per mode; settings.locationEnabled is read as an initial gate.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

  useEffect(() => () => stopEverything(), []);

  // Keep the mobile screen awake while actively recording (best-effort; browser
  // support varies and it fails silently where unavailable). The lock is auto-
  // released when the tab is hidden, so we re-acquire it when it becomes visible.
  useEffect(() => {
    const active = mode === "live" && recording && !paused;
    if (!active || !("wakeLock" in navigator)) return;
    let cancelled = false;
    const acquire = async () => {
      try {
        wakeLockRef.current = await navigator.wakeLock.request("screen");
      } catch {
        /* unsupported or denied — ignore */
      }
    };
    const onVisibility = () => {
      if (document.visibilityState === "visible" && !cancelled) acquire();
    };
    acquire();
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      cancelled = true;
      document.removeEventListener("visibilitychange", onVisibility);
      if (wakeLockRef.current) {
        wakeLockRef.current.release().catch(() => {});
        wakeLockRef.current = null;
      }
    };
  }, [mode, recording, paused]);

  const startTimer = () => {
    timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
  };

  const startWatch = () => {
    watchRef.current = navigator.geolocation.watchPosition(
      (pos) => {
        const p = { lat: pos.coords.latitude, lng: pos.coords.longitude };
        const last = lastRef.current;
        // Drop GPS jitter < ~4m so the polyline stays clean.
        if (!last || haversineKm([last.lat, last.lng], [p.lat, p.lng]) >= 0.004) {
          lastRef.current = p;
          setPoints((prev) => [...prev, p]);
          setCenter([p.lat, p.lng]);
        }
      },
      () => setGeoError("Location access is required to record. Please allow location and try again."),
      { enableHighAccuracy: true, maximumAge: 1000, timeout: 15000 }
    );
  };

  const handleStart = () => {
    if (!settings.locationEnabled) {
      setGeoError("Location features are turned off. Enable them in Settings to record live routes.");
      return;
    }
    if (!navigator.geolocation) {
      setGeoError("Geolocation is not supported on this device.");
      return;
    }
    setGeoError(null);
    setRecording(true);
    setPaused(false);
    lastRef.current = null;
    setPoints([]);
    setElapsed(0);
    startWatch();
    startTimer();
  };

  const handlePause = () => {
    setPaused(true);
    stopEverything();
  };

  const handleResume = () => {
    setPaused(false);
    startWatch();
    startTimer();
  };

  const handleStop = () => {
    stopEverything();
    setRecording(false);
    setPaused(false);
    if (points.length < 2) {
      toast.error("Not enough movement recorded yet — drive a little further.");
      return;
    }
    setSaveOpen(true);
  };

  const addManualPoint = (p) => setPoints((prev) => [...prev, p]);
  const undoPoint = () => setPoints((prev) => prev.slice(0, -1));
  const clearPoints = () => setPoints([]);

  const durationForSave = mode === "live" ? elapsed : null;

  const title =
    mode === "live" ? "Record a route" : mode === "manual" ? "Draw a route" : "Import route";
  const Icon = mode === "live" ? Radio : mode === "manual" ? MousePointerClick : Upload;

  return (
    <div data-testid="route-record-page">
      <Link
        to="/routes"
        className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-sm font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Back to routes
      </Link>

      <div className="mb-5 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Icon className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          {title}
        </h1>
      </div>

      {/* Live stats bar */}
      <div className="mb-4 flex flex-wrap gap-3">
        <div className="flex items-center gap-2 rounded-xl border-2 border-border bg-card px-4 py-2 font-fredoka">
          <RouteIcon className="h-4 w-4 text-primary" />
          <span data-testid="route-live-distance" className="font-bold text-foreground">
            {formatDistance(distance)}
          </span>
        </div>
        {mode === "live" && (
          <div className="flex items-center gap-2 rounded-xl border-2 border-border bg-card px-4 py-2 font-fredoka">
            <Clock className="h-4 w-4 text-primary" />
            <span data-testid="route-live-time" className="font-bold text-foreground">
              {formatDuration(elapsed)}
            </span>
          </div>
        )}
        <div className="flex items-center gap-2 rounded-xl border-2 border-border bg-card px-4 py-2 font-fredoka">
          <MapPin className="h-4 w-4 text-primary" />
          <span className="font-bold text-foreground">{points.length} pts</span>
        </div>
      </div>

      {geoError && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border-2 border-destructive/50 bg-destructive/10 px-4 py-3 font-nunito text-sm text-destructive">
          <AlertTriangle className="h-4 w-4 shrink-0" /> {geoError}
        </div>
      )}

      {mode === "live" && recording && (
        <p className="mb-3 font-nunito text-sm text-muted-foreground">
          The screen will stay awake while recording. Keep this tab open while driving — background tracking isn't possible in a browser.
        </p>
      )}
      {mode === "manual" && (
        <p className="mb-3 font-nunito text-sm text-muted-foreground">
          Tap the map to drop waypoints along your route.
        </p>
      )}

      <div className="card-cozy overflow-hidden p-0">
        <RouteMap
          points={points}
          center={center}
          zoom={zoom}
          follow={mode === "live" && recording && !paused}
          height="58vh"
          onMapClick={mode === "manual" ? addManualPoint : undefined}
        />
      </div>

      {/* Controls */}
      <div className="mt-5 flex flex-wrap gap-3">
        {mode === "live" && (
          <>
            {!recording ? (
              <button
                data-testid="route-start-btn"
                onClick={handleStart}
                className="btn-primary-cozy flex items-center gap-2 px-6 py-3"
              >
                <Play className="h-4 w-4" /> Start recording
              </button>
            ) : (
              <>
                {paused ? (
                  <button
                    data-testid="route-resume-btn"
                    onClick={handleResume}
                    className="btn-primary-cozy flex items-center gap-2 px-6 py-3"
                  >
                    <Play className="h-4 w-4" /> Resume
                  </button>
                ) : (
                  <button
                    data-testid="route-pause-btn"
                    onClick={handlePause}
                    className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-6 py-3 font-fredoka font-semibold text-foreground transition-transform active:translate-y-1 active:border-b-2"
                  >
                    <Pause className="h-4 w-4" /> Pause
                  </button>
                )}
                <button
                  data-testid="route-stop-btn"
                  onClick={handleStop}
                  className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-destructive bg-destructive px-6 py-3 font-fredoka font-semibold text-destructive-foreground transition-transform active:translate-y-1 active:border-b-2"
                >
                  <Square className="h-4 w-4" /> Stop & save
                </button>
              </>
            )}
          </>
        )}

        {mode === "manual" && (
          <>
            <button
              data-testid="route-undo-btn"
              onClick={undoPoint}
              disabled={!points.length}
              className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-5 py-3 font-fredoka font-semibold text-foreground transition-transform active:translate-y-1 active:border-b-2 disabled:opacity-50"
            >
              <Undo2 className="h-4 w-4" /> Undo
            </button>
            <button
              data-testid="route-clear-btn"
              onClick={clearPoints}
              disabled={!points.length}
              className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-5 py-3 font-fredoka font-semibold text-foreground transition-transform active:translate-y-1 active:border-b-2 disabled:opacity-50"
            >
              <Trash2 className="h-4 w-4" /> Clear
            </button>
            <button
              data-testid="route-save-btn"
              onClick={() => setSaveOpen(true)}
              disabled={points.length < 2}
              className="btn-primary-cozy flex items-center gap-2 px-6 py-3 disabled:opacity-50"
            >
              Save route
            </button>
          </>
        )}

        {mode === "gpx" && (
          <button
            data-testid="route-save-btn"
            onClick={() => setSaveOpen(true)}
            disabled={points.length < 2}
            className="btn-primary-cozy flex items-center gap-2 px-6 py-3 disabled:opacity-50"
          >
            Save imported route
          </button>
        )}
      </div>

      <RouteSaveDialog
        open={saveOpen}
        onOpenChange={setSaveOpen}
        points={points}
        durationSec={durationForSave}
        source={mode}
      />
    </div>
  );
}
