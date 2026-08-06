import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Crown, ScanLine, PartyPopper, X, Aperture } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import CapturePanel from "@/components/CapturePanel";
import ProcessingOverlay from "@/components/ProcessingOverlay";
import ResultView from "@/components/ResultView";
import LocationPicker from "@/components/LocationPicker";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { useTheme } from "@/context/ThemeContext";
import { announceBadges, announceLevelUp } from "@/lib/badges";
import { announceQuests } from "@/lib/quests";
import { playSfx } from "@/lib/sfx";
import DailyQuests from "@/components/DailyQuests";
import PageHeader from "@/components/PageHeader";
import BackgroundPicker from "@/components/BackgroundPicker";
import { pushRecentBackground } from "@/lib/bgRecents";

const AF_GAG_KEY = "pg-april-gag";

export default function ScanPage() {
  const [status, setStatus] = useState("idle"); // idle | processing | done
  const [result, setResult] = useState(null);
  const [collecting, setCollecting] = useState(false);
  const [owned, setOwned] = useState(false);
  const [notes, setNotes] = useState("");
  const [traits, setTraits] = useState([]);
  const [background, setBackground] = useState({ mode: "default" });
  const [captureImage, setCaptureImage] = useState(null);
  const [canScan, setCanScan] = useState(false);
  const [usage, setUsage] = useState(null);

  const handleCaptureChange = ({ image, canScan: ready }) => {
    setCaptureImage(image);
    setCanScan(ready);
  };
  const { user, checkAuth, logout } = useAuth();
  const { settings, fireThemeEvent } = useSettings();
  const { holiday } = useTheme();
  const navigate = useNavigate();

  // April Fools' one-day-only harmless gag — shows once during the window, tied
  // to the active holiday so it respects the season (and PG_HOLIDAY_OVERRIDE).
  const aprilFools = holiday?.id === "aprilfools";
  const [gagDismissed, setGagDismissed] = useState(
    () => localStorage.getItem(AF_GAG_KEY) === String(new Date().getFullYear())
  );
  const dismissGag = () => {
    setGagDismissed(true);
    try {
      localStorage.setItem(AF_GAG_KEY, String(new Date().getFullYear()));
    } catch {
      /* ignore */
    }
  };

  // Free-tier scan quota (real users only) — drives the usage bar + post-scan Go Pro nudge.
  const showScanCount = !!user && !user.is_guest && !user.is_pro && user.scan_limit != null;
  const scansLeft = showScanCount ? Math.max(0, user.scan_limit - (user.scans_used || 0)) : null;

  // Monthly scan ceiling meter (applies to ALL real users — cost backstop).
  const showMeter = !!user && !user.is_guest && usage != null;
  const loadUsage = async () => {
    if (!user || user.is_guest) return;
    try {
      const { data } = await api.get("/scan/usage");
      setUsage(data);
    } catch { /* non-critical */ }
  };
  useEffect(() => {
    loadUsage();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.user_id, user?.is_guest]);

  // Location state (optional).
  const [locEnabled, setLocEnabled] = useState(false);
  const [location, setLocation] = useState(null);
  const [precision, setPrecision] = useState(settings.defaultPrecision);

  // Respect the user's saved default precision, including when it arrives via
  // async account hydration after this page has already mounted.
  useEffect(() => {
    setPrecision(settings.defaultPrecision);
  }, [settings.defaultPrecision]);

  const goSignup = async () => {
    localStorage.setItem("pg-signup-intent", "1");
    await logout();
    navigate("/login?mode=register");
  };

  const handleImage = async (base64) => {
    setResult(null);
    setOwned(false);
    setNotes("");
    setTraits([]);
    setStatus("processing");
    playSfx("scan");

    // Demo/guest: mimic the scan flow with a pre-made sample sprite — no AI call.
    if (user?.is_guest) {
      try {
        await new Promise((r) => setTimeout(r, 1600));
        const { data } = await api.get("/demo/recognize");
        setResult(data);
        setStatus("done");
        toast.success(`Identified: ${data.make} ${data.model}`, {
          description: "Demo sprite — sign up to scan your own vehicles.",
        });
      } catch {
        toast.error("Demo scan failed. Please try again.");
        setStatus("idle");
      }
      return;
    }

    const payload = { image_base64: base64 };
    if (background && (background.mode !== "default" || (background.finish && background.finish !== "none"))) {
      payload.background = background;
      pushRecentBackground(background);
    }
    if (locEnabled && location) {
      payload.lat = location.lat;
      payload.lng = location.lng;
      payload.location_precision = precision;
    }
    try {
      const { data: job } = await api.post("/recognize", payload);
      // Async job: poll for the result so the slow AI work doesn't hold the request.
      const jobId = job.job_id;
      const started = Date.now();
      let data = null;
      while (Date.now() - started < 150000) {
        await new Promise((r) => setTimeout(r, 2000));
        const { data: st } = await api.get(`/recognize/status/${jobId}`);
        if (st.status === "done") { data = st; break; }
        if (st.status === "error") throw new Error(st.detail || "Recognition failed.");
      }
      if (!data) throw new Error("This scan is taking longer than usual. Please try again.");
      setResult(data.record);
      setStatus("done");
      checkAuth(); // refresh scan usage
      loadUsage(); // refresh the monthly scan meter
      // Secret-theme signals: night scan (local time) + re-sync milestone unlocks.
      const hr = new Date().getHours();
      fireThemeEvent(hr >= 20 || hr < 5 ? "night_scan" : "sync");
      const vt = (data.record.vehicle_type || "").toLowerCase();
      const detected = vt && !["none", "unknown", "n/a", ""].includes(vt);
      if (!detected) {
        toast.warning("That's not something you can ride!", {
          description:
            data.record.hint ||
            "Try a car, bike, boat, plane, or other vehicle with moving parts.",
        });
      } else {
        toast.success(`Identified: ${data.record.make} ${data.record.model}`);
      }
    } catch (e) {
      const detail = e.response?.data?.detail;
      const msg = typeof detail === "string" ? detail : (e.message || "Recognition failed. Try another image.");
      if (e.response?.status === 402 && /scan/i.test(msg)) {
        toast.error(msg, {
          action: { label: "Go Pro", onClick: () => navigate("/pro") },
          duration: 8000,
        });
      } else {
        toast.error(msg);
      }
      setStatus("idle");
    }
  };

  const handleScanAgain = async () => {
    // Discard the uncollected scan so it never accumulates (real users only).
    if (!user?.is_guest && result?.id) {
      api.delete(`/garage/${result.id}`).catch(() => {});
    }
    setResult(null);
    setOwned(false);
    setNotes("");
    setTraits([]);
    setStatus("idle");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleCollect = async (thenScan = false) => {
    if (!result?.id || collecting) return;
    const detected = (result.vehicle_type || "").toLowerCase();
    if (["", "none", "unknown", "n/a"].includes(detected)) {
      toast.error("No vehicle to collect. Try scanning again.");
      return;
    }
    setCollecting(true);
    try {
      const { data } = await api.post(`/garage/${result.id}/collect`, { owned, notes: notes.trim() || null, traits });
      playSfx("collect");
      toast.success(`Collected: ${result.make} ${result.model}`);
      announceBadges(data.new_badges);
      announceQuests(data.completed_quests, data.quest_streak_milestone);
      announceLevelUp(data.level_up);
      if (thenScan) {
        setResult(null);
        setOwned(false);
        setNotes("");
        setTraits([]);
        setStatus("idle");
        window.scrollTo({ top: 0, behavior: "smooth" });
      } else {
        navigate("/garage");
      }
    } catch (e) {
      toast.error("Couldn't collect this scan. Please try again.");
    } finally {
      setCollecting(false);
    }
  };

  return (
    <div data-testid="scan-page">
      <PageHeader
        icon={ScanLine}
        title="Scan"
        subtitle="Point your camera at any vehicle and the AI renders it into a pixel-art sprite."
        testid="scan-header"
      />
      {aprilFools && !gagDismissed && status !== "processing" && (
        <div
          data-testid="april-fools-gag"
          className="mb-8 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-primary/50 bg-primary/10 px-5 py-4"
        >
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <PartyPopper className="h-5 w-5" />
          </span>
          <div className="flex-1">
            <p className="font-fredoka text-base font-bold text-foreground">
              System notice: Rubber Duck Protocol active
            </p>
            <p className="font-nunito text-sm text-muted-foreground">
              Due to a rare cosmic glitch, any vehicle you scan today may be legally
              reclassified as a rubber duck. Our lawyers are quacking on it. Scan responsibly!
              <span className="ml-1 font-semibold text-primary">Happy April Fools'</span>
            </p>
          </div>
          <button
            data-testid="april-fools-gag-dismiss"
            onClick={dismissGag}
            aria-label="Dismiss"
            className="shrink-0 rounded-lg p-1.5 text-muted-foreground hover:bg-muted"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
      {showScanCount && status !== "done" && (
        <div
          data-testid="scan-usage"
          className="mb-8 flex flex-wrap items-center gap-3 rounded-xl border-2 border-border bg-card px-4 py-2.5"
        >
          <span className="font-nunito text-sm text-foreground">
            <span className="font-bold">{scansLeft}</span>{" "}
            of {user.scan_limit} free scans left this month
          </span>
          <button
            onClick={() => navigate("/pro")}
            className="flex items-center gap-1.5 font-fredoka text-sm font-semibold text-primary hover:opacity-70"
          >
            <Crown className="h-3.5 w-3.5" /> Go unlimited
          </button>
        </div>
      )}

      {showMeter && status !== "done" && (
        <div
          data-testid="scan-monthly-meter"
          className="mb-8 rounded-xl border-2 border-border bg-card px-4 py-3"
        >
          <div className="mb-2 flex items-center justify-between gap-3">
            <span className="font-nunito text-sm text-foreground">
              {usage.remaining === 0 ? (
                <span className="font-semibold text-destructive">
                  Monthly scan limit reached — resets on the 1st
                </span>
              ) : (
                <>
                  <span className="font-bold" data-testid="scan-meter-remaining">{usage.remaining}</span>{" "}
                  of {usage.ceiling} scans left this month
                </>
              )}
            </span>
            <span className="shrink-0 font-vt323 text-xs uppercase tracking-wider text-muted-foreground">
              {usage.used}/{usage.ceiling}
            </span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
            <div
              data-testid="scan-meter-bar"
              className={`h-full transition-all ${
                usage.remaining === 0
                  ? "bg-destructive"
                  : usage.remaining <= usage.ceiling * 0.15
                  ? "bg-amber-500"
                  : "bg-primary"
              }`}
              style={{ width: `${Math.min(100, Math.round((usage.used / usage.ceiling) * 100))}%` }}
            />
          </div>
        </div>
      )}

      {status === "done" && result ? (
        <>
          {showScanCount && (
            <div
              data-testid="scan-limit-nudge"
              className={`mb-6 flex flex-col gap-3 rounded-2xl border-2 border-b-4 px-5 py-4 sm:flex-row sm:items-center sm:justify-between ${
                scansLeft <= 2
                  ? "border-primary/50 bg-primary/10"
                  : "border-border bg-card"
              }`}
            >
              <div className="flex items-start gap-3">
                <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
                  <Crown className="h-5 w-5" />
                </span>
                <div>
                  <p className="font-fredoka text-base font-bold text-foreground">
                    {scansLeft === 0
                      ? "That was your last free scan this month"
                      : `${scansLeft} free ${scansLeft === 1 ? "scan" : "scans"} left this month`}
                  </p>
                  <p className="font-nunito text-sm text-muted-foreground">
                    Go Pro for unlimited scans, zero ads, and members-only perks.
                  </p>
                </div>
              </div>
              <button
                data-testid="scan-nudge-pro-btn"
                onClick={() => navigate("/pro")}
                className="btn-primary-cozy flex shrink-0 items-center justify-center gap-2 px-5 py-2.5 text-sm"
              >
                <Crown className="h-4 w-4" /> Go Pro
              </button>
            </div>
          )}
          <ResultView
          result={result}
          collecting={collecting}
          owned={owned}
          setOwned={setOwned}
          onScanAgain={handleScanAgain}
          onCollect={() => handleCollect(false)}
          onCollectAndScan={() => handleCollect(true)}
          notes={notes}
          setNotes={setNotes}
          traits={traits}
          setTraits={setTraits}
          demo={user?.is_guest}
          onSignup={goSignup}
        />
        </>
      ) : status === "processing" ? (
        <ProcessingOverlay />
      ) : (
        <>
          <DailyQuests className="mb-6" only="scan" />
          <CapturePanel onChange={handleCaptureChange} demo={user?.is_guest} />
          {!user?.is_guest && (
            <BackgroundPicker value={background} onChange={setBackground} />
          )}
          {!user?.is_guest && settings.locationEnabled && (
            <LocationPicker
              location={location}
              setLocation={setLocation}
              precision={precision}
              setPrecision={setPrecision}
              enabled={locEnabled}
              setEnabled={setLocEnabled}
            />
          )}
          <div className="mt-6">
            <button
              data-testid="scan-analyze-btn"
              disabled={!canScan}
              onClick={() => captureImage && handleImage(captureImage)}
              className="btn-primary-cozy flex w-full items-center justify-center gap-2 px-6 py-3.5 text-base disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Aperture className="h-4 w-4" /> Scan &amp; Analyze
            </button>
            {!canScan && (
              <p className="mt-2 text-center font-nunito text-xs text-muted-foreground">
                Add a photo{!user?.is_guest && " and confirm image rights"} to scan.
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
