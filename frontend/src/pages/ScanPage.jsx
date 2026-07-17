import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Crown, ScanLine, Lock } from "lucide-react";
import api from "@/lib/api";
import CapturePanel from "@/components/CapturePanel";
import ProcessingOverlay from "@/components/ProcessingOverlay";
import ResultView from "@/components/ResultView";
import LocationPicker from "@/components/LocationPicker";
import AdSlot from "@/components/AdSlot";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { announceBadges } from "@/lib/badges";
import { announceQuests } from "@/lib/quests";
import DailyQuests from "@/components/DailyQuests";

export default function ScanPage() {
  const [status, setStatus] = useState("idle"); // idle | processing | done
  const [result, setResult] = useState(null);
  const [collecting, setCollecting] = useState(false);
  const [owned, setOwned] = useState(false);
  const [notes, setNotes] = useState("");
  const [traits, setTraits] = useState([]);
  const { user, checkAuth, logout } = useAuth();
  const { settings } = useSettings();
  const navigate = useNavigate();

  // Location state (optional).
  const [locEnabled, setLocEnabled] = useState(false);
  const [location, setLocation] = useState(null);
  const [precision, setPrecision] = useState(settings.defaultPrecision);

  const goSignup = async () => {
    localStorage.setItem("pg-signup-intent", "1");
    await logout();
  };

  const handleImage = async (base64) => {
    setResult(null);
    setOwned(false);
    setNotes("");
    setTraits([]);
    setStatus("processing");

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
    if (locEnabled && location) {
      payload.lat = location.lat;
      payload.lng = location.lng;
      payload.location_precision = precision;
    }
    try {
      const { data } = await api.post("/recognize", payload);
      setResult(data.record);
      setStatus("done");
      checkAuth(); // refresh scan usage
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
      const msg = typeof detail === "string" ? detail : "Recognition failed. Try another image.";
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
      toast.success(`Collected: ${result.make} ${result.model}`);
      announceBadges(data.new_badges);
      announceQuests(data.completed_quests);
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
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <ScanLine className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Scan
        </h1>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Point your camera at any car, bike, plane, boat, or tractor and let the AI work its magic.
        Every scan becomes a crisp pixel-art sprite for your garage — so, what are you rolling up on today?
      </p>
      {user && !user.is_guest && !user.is_pro && user.scan_limit != null && (
        <div
          data-testid="scan-usage"
          className="mb-8 flex flex-wrap items-center gap-3 rounded-xl border-2 border-border bg-card px-4 py-2.5"
        >
          <span className="font-nunito text-sm text-foreground">
            <span className="font-bold">{Math.max(0, user.scan_limit - (user.scans_used || 0))}</span>{" "}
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

      {status === "done" && result ? (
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
      ) : status === "processing" ? (
        <ProcessingOverlay />
      ) : (
        <>
          <DailyQuests className="mb-6" only="scan" />
          {user?.is_guest && (
            <div
              data-testid="demo-scan-note"
              className="mb-5 flex items-start gap-3 rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 px-4 py-3"
            >
              <Lock className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
              <p className="font-nunito text-sm text-foreground">
                <strong>Demo scan:</strong> we've loaded a sample photo for you — hit
                Scan &amp; Analyze to watch it become a pixel sprite (no AI is used in demo mode).{" "}
                <button
                  data-testid="demo-scan-signup-inline"
                  onClick={goSignup}
                  className="font-semibold text-primary underline-offset-2 hover:underline"
                >
                  Sign up
                </button>{" "}
                to scan your own rides for real.
              </p>
            </div>
          )}
          <CapturePanel onImage={handleImage} demo={user?.is_guest} />
          {!user?.is_guest && (
            <LocationPicker
              location={location}
              setLocation={setLocation}
              precision={precision}
              setPrecision={setPrecision}
              enabled={locEnabled}
              setEnabled={setLocEnabled}
            />
          )}
        </>
      )}

      <AdSlot slot="" testid="ad-scan-bottom" className="mt-8" />
    </div>
  );
}
