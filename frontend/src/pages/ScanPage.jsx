import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import CollectConfirmDialog from "@/components/CollectConfirmDialog";
import { Camera, PartyPopper, X, Aperture } from "lucide-react";
import { photoForm } from "@/lib/image";
import api, { moderationReject } from "@/lib/api";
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
import FirstUseTip from "@/components/FirstUseTip";
import { TIPS } from "@/lib/tips";
import OwnKeyPrompt from "@/components/OwnKeyPrompt";
import SpriteBillingNotice from "@/components/SpriteBillingNotice";
import RenderStep from "@/components/RenderStep";
import CaptureModeChooser from "@/components/CaptureModeChooser";
import ManualEntryForm from "@/components/ManualEntryForm";
import SpotDateTime from "@/components/SpotDateTime";
import { getLastStyle } from "@/lib/bgRecents";

const AF_GAG_KEY = "pg-april-gag";

const RERATE_FAILED_MSG = "Couldn't re-rate this vehicle's rarity, so it has been cleared.";

export default function ScanPage() {
  const [status, setStatus] = useState("idle"); // idle | processing | done
  const [scanStage, setScanStage] = useState("checking"); // checking | identifying | drawing_sprite
  const [scanError, setScanError] = useState(null); // message when a scan fails mid-way
  const [result, setResult] = useState(null);
  const [resultStep, setResultStep] = useState("identify"); // identify | render
  const [collecting, setCollecting] = useState(false);
  const [owned, setOwned] = useState(false);
  const [visibility, setVisibility] = useState("public");
  const [confirmCollect, setConfirmCollect] = useState(false);
  const [savingDetails, setSavingDetails] = useState(false);
  const [notes, setNotes] = useState("");
  const [traits, setTraits] = useState([]);
  const [collectErrors, setCollectErrors] = useState({});
  const [background, setBackground] = useState({ mode: "default" });
  const [artStyle, setArtStyle] = useState(getLastStyle);
  const [captureImage, setCaptureImage] = useState(null);
  const [capturePreview, setCapturePreview] = useState(null);
  const [canScan, setCanScan] = useState(false);
  const [usage, setUsage] = useState(null);
  // EXIF (date + GPS) from an uploaded photo, and the chosen spot date/time.
  const [photoMeta, setPhotoMeta] = useState(null);
  const [spotSource, setSpotSource] = useState("now");
  const [spottedAt, setSpottedAt] = useState(null);
  // Quick make/model/year corrections made on the result screen before collecting.
  const [detailEdits, setDetailEdits] = useState({});

  const handleCaptureChange = ({ image, preview, canScan: ready, meta }) => {
    setCaptureImage(image);
    setCapturePreview(preview || null);
    setCanScan(ready);
    setPhotoMeta(meta || null);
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

  // Scanning runs on the user's own Gemini key, Owner included.
  const needsKey = !!user && !user.is_guest && usage?.needs_own_key;
  // Scan with AI or enter details by hand; keyless members start on the manual path.
  const [mode, setMode] = useState(null);
  const captureMode = mode || (needsKey ? "manual" : "scan");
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
    setVisibility("public");
    setNotes("");
    setTraits([]);
    setDetailEdits({});
    setStatus("processing");
    setScanStage("checking");
    setScanError(null);
    setResultStep("identify");
    playSfx("scan");

    // Demo/guest: mimic the scan flow with a pre-made sample sprite — no AI call.
    if (user?.is_guest) {
      try {
        await new Promise((r) => setTimeout(r, 1600));
        const { data } = await api.get("/demo/recognize");
        setResult(data);
        setStatus("done");
        toast.success(`Identified: ${data.make} ${data.model}`, {
          description: "Demo artwork — sign up to capture your own vehicles.",
        });
      } catch {
        toast.error("Demo capture failed. Please try again.");
        setStatus("idle");
      }
      return;
    }

    // Two-step flow: scanning only IDENTIFIES the vehicle. The art is rendered
    // later as a deliberate second step, so no style/background/sprite work here.
    const payload = {};
    if (!user?.is_guest) payload.make_sprite = false;
    if (locEnabled && location) {
      payload.lat = location.lat;
      payload.lng = location.lng;
      payload.location_precision = precision;
    }
    if (spottedAt) payload.spotted_at = spottedAt;
    try {
      const { data: job } = await api.post("/recognize/upload", await photoForm(base64, payload));
      // Async job: poll for the result so the slow AI work doesn't hold the request.
      const jobId = job.job_id;
      const started = Date.now();
      let data = null;
      while (Date.now() - started < 150000) {
        await new Promise((r) => setTimeout(r, 2000));
        const { data: st } = await api.get(`/recognize/status/${jobId}`);
        if (st.stage) setScanStage(st.stage);
        if (st.status === "done") { data = st; break; }
        if (st.status === "error") {
          const err = new Error(st.detail || "Recognition failed.");
          err.code = st.error_code;
          throw err;
        }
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
      if (detail?.code === "own_key_required") {
        toast.error(detail.message, {
          action: { label: "Add key", onClick: () => navigate("/settings#ai-key") },
          duration: 8000,
        });
        loadUsage();
        setStatus("idle");
      } else if (e.code === "own_key") {
        toast.error(msg, {
          action: { label: "Update key", onClick: () => navigate("/settings#ai-key") },
          duration: 10000,
        });
        setStatus("idle");
      } else {
        // Keep the overlay mounted and mark the current step failed so the user
        // sees exactly where the scan stopped, with a Try again action.
        setScanError(msg);
      }
    }
  };

  const handleScanAgain = async () => {
    // Discard the uncollected scan so it never accumulates (real users only).
    if (!user?.is_guest && result?.id) {
      api.delete(`/garage/${result.id}`).catch(() => {});
    }
    setResult(null);
    setResultStep("identify");
    setOwned(false);
    setVisibility("public");
    setNotes("");
    setTraits([]);
    setDetailEdits({});
    setStatus("idle");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  // Full restart: unlike "Scan Again" (which keeps the photo + choices), this
  // discards everything and returns to a blank capture flow.
  const handleAbandon = async () => {
    if (!user?.is_guest && result?.id) {
      api.delete(`/garage/${result.id}`).catch(() => {});
    }
    setResult(null);
    setResultStep("identify");
    setOwned(false);
    setVisibility("public");
    setNotes("");
    setTraits([]);
    setDetailEdits({});
    setCaptureImage(null);
    setCapturePreview(null);
    setPhotoMeta(null);
    setBackground({ mode: "default" });
    setLocEnabled(false);
    setLocation(null);
    setPrecision(settings.defaultPrecision);
    setSpotSource("now");
    setSpottedAt(null);
    setScanError(null);
    setMode(null);
    setStatus("idle");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleGoRender = async () => {
    // Persist any detail corrections to the draft record first so the render
    // reflects them, then advance to the render step.
    if (savingDetails) return; // one save (and one AI re-rating) at a time
    if (!user?.is_guest && result?.id && Object.keys(detailEdits).length) {
      const sent = detailEdits;
      setSavingDetails(true);
      try {
        const { data } = await api.patch(`/garage/${result.id}/details`, sent);
        const { status: _s, rarity_rerate_failed: rerateFailed, ...saved } = data || {};
        setResult((r) => (r ? { ...r, ...saved } : r)); // e.g. the re-rated rarity
        // Keep anything edited while the save was in flight.
        setDetailEdits((cur) => Object.fromEntries(Object.entries(cur).filter(([k, v]) => sent[k] !== v)));
        if (rerateFailed) toast.warning(RERATE_FAILED_MSG);
      } catch (err) {
        // Don't spend a render on the uncorrected vehicle.
        const d = err?.response?.data?.detail;
        toast.error((typeof d === "string" ? d : d?.message) || "Couldn't save your changes. Please try again.");
        return;
      } finally {
        setSavingDetails(false);
      }
    }
    setResultStep("render");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleCollect = async (thenScan = false) => {
    if (!result?.id || collecting || savingDetails) return;
    const detected = (result.vehicle_type || "").toLowerCase();
    if (["", "none", "unknown", "n/a"].includes(detected)) {
      toast.error("No vehicle to collect. Try scanning again.");
      return;
    }
    setCollecting(true);
    setCollectErrors({});
    try {
      const { data } = await api.post(`/garage/${result.id}/collect`, { owned, visibility, notes: notes.trim() || null, traits, ...detailEdits });
      playSfx("collect");
      toast.success(`Collected: ${result.make} ${result.model}`);
      if (data.rarity_rerate_failed) toast.warning(RERATE_FAILED_MSG);
      announceBadges(data.new_badges);
      announceQuests(data.completed_quests, data.quest_streak_milestone);
      announceLevelUp(data.level_up);
      if (thenScan) {
        setResult(null);
        setResultStep("identify");
        setOwned(false);
        setVisibility("public");
        setNotes("");
        setTraits([]);
        setDetailEdits({});
        // Collected this one — start a fresh capture for the NEXT vehicle.
        setCaptureImage(null);
        setCapturePreview(null);
        setPhotoMeta(null);
        setStatus("idle");
        window.scrollTo({ top: 0, behavior: "smooth" });
      } else {
        navigate("/garage");
      }
    } catch (e) {
      const m = moderationReject(e);
      if (m) {
        setCollectErrors({ [m.field]: m.message });
        // Inline errors live on the details view — return there so the message is visible.
        setResultStep("identify");
      } else {
        const detail = e.response?.data?.detail;
        toast.error(typeof detail === "string" ? detail : detail?.message || "Couldn't collect this spot. Please try again.");
      }
    } finally {
      setCollecting(false);
    }
  };

  return (
    <div data-testid="scan-page">
      <PageHeader
        icon={Camera}
        title="Capture"
        subtitle="Spot any vehicle, then let AI scan it or add the details yourself."
        testid="scan-header"
      />
      {aprilFools && !gagDismissed && status !== "processing" && (
        <div
          data-testid="april-fools-gag"
          className="mb-8 flex items-start gap-3 rounded-2xl border-2 border-b-4 border-border bg-muted px-5 py-4"
        >
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-muted text-foreground">
            <PartyPopper className="icon-lg" />
          </span>
          <div className="flex-1">
            <p className="font-fredoka text-sub font-bold text-foreground">
              System notice: Rubber Duck Protocol active
            </p>
            <p className="font-nunito text-body text-muted-foreground">
              Due to a rare cosmic glitch, any vehicle you capture today may be legally
              reclassified as a rubber duck. Our lawyers are quacking on it. Scan responsibly!
              <span className="ml-1 font-semibold text-foreground">Happy April Fools'</span>
            </p>
          </div>
          <button
            data-testid="april-fools-gag-dismiss"
            onClick={dismissGag}
            aria-label="Dismiss"
            className="btn-ghost-cozy btn-icon-sm"
          >
            <X className="icon-md" />
          </button>
        </div>
      )}
      {status === "done" && result ? (
        resultStep === "render" && !user?.is_guest ? (
          <RenderStep
            result={result}
            artStyle={artStyle}
            setArtStyle={setArtStyle}
            background={background}
            setBackground={setBackground}
            onBack={() => { setResultStep("identify"); window.scrollTo({ top: 0, behavior: "smooth" }); }}
            onCollect={() => setConfirmCollect(true)}
            collecting={collecting}
            canUseAi={!needsKey}
            onSpriteSaved={(_id, sprite, st = "ok") => setResult((r) => (r ? { ...r, sprite_image: sprite, sprite_status: st } : r))}
          />
        ) : (
          <ResultView
          result={result}
          step={resultStep}
          collecting={collecting}
          savingDetails={savingDetails}
          owned={owned}
          setOwned={setOwned}
          visibility={visibility}
          setVisibility={setVisibility}
          onScanAgain={handleScanAgain}
          onAbandon={handleAbandon}
          onGoRender={!user?.is_guest && !needsKey ? handleGoRender : undefined}
          onCollect={() => setConfirmCollect(true)}
          notes={notes}
          setNotes={(v) => { setNotes(v); setCollectErrors((p) => (p.notes ? { ...p, notes: undefined } : p)); }}
          traits={traits}
          setTraits={setTraits}
          demo={user?.is_guest}
          onSignup={goSignup}
          canUseAi={!needsKey}
          fieldErrors={collectErrors}
          onEditDetails={(patch) => {
            setResult((r) => (r ? { ...r, ...patch } : r));
            setDetailEdits((e) => ({ ...e, ...patch }));
            setCollectErrors((p) => (p.details ? { ...p, details: undefined } : p));
          }}
          onSpriteSaved={(_id, sprite, st = "ok") => setResult((r) => (r ? { ...r, sprite_image: sprite, sprite_status: st } : r))}
        />
        )
      ) : status === "processing" ? (
        <ProcessingOverlay
          stage={scanStage}
          showSprite={false}
          failed={!!scanError}
          errorMsg={scanError}
          onRetry={() => { setScanError(null); setStatus("idle"); }}
        />
      ) : (
        <div data-testid="capture-entry" className="mx-auto max-w-lg">  {/* same column as Add a Route / Host an Event */}
          {captureMode === "scan" && !needsKey && usage?.sprites_need_billing && (
            <SpriteBillingNotice compact testid="scan-sprite-billing" onRechecked={loadUsage} />
          )}
          <FirstUseTip id="scan" {...TIPS.scan} className="mb-6" />
          <DailyQuests className="mb-6" only="scan" />
          <CapturePanel onChange={handleCaptureChange} demo={user?.is_guest} initialImage={capturePreview} initialMeta={photoMeta} />
          {!user?.is_guest && <CaptureModeChooser value={captureMode} onChange={setMode} />}
          {captureMode === "scan" && needsKey ? (
            <div className="mt-6"><OwnKeyPrompt onAdd={() => navigate("/settings#ai-key")} /></div>
          ) : (
            <>
              {!user?.is_guest && (
                <SpotDateTime
                  source={spotSource}
                  setSource={setSpotSource}
                  value={spottedAt}
                  onChange={setSpottedAt}
                  photoCapturedAt={photoMeta?.capturedAt}
                />
              )}
              {!user?.is_guest && settings.locationEnabled && (
                <LocationPicker
                  location={location}
                  setLocation={setLocation}
                  precision={precision}
                  setPrecision={setPrecision}
                  enabled={locEnabled}
                  setEnabled={setLocEnabled}
                  photoLocation={photoMeta?.gps}
                />
              )}
              {captureMode === "manual" && !user?.is_guest ? (
                <ManualEntryForm
                  image={captureImage}
                  ready={canScan}
                  locationPayload={locEnabled && location ? { lat: location.lat, lng: location.lng, location_precision: precision } : {}}
                  spottedAt={spottedAt}
                  onSaved={(rec) => {
                    setResult(rec);
                    setOwned(false);
                    setVisibility("public");
                    setNotes("");
                    setTraits([]);
                    setDetailEdits({});
                    setStatus("done");
                    toast.success(`Saved: ${rec.make} ${rec.model}`);
                  }}
                />
              ) : (
                <div className="mt-6">
                  <button
                    data-testid="scan-analyze-btn"
                    disabled={!canScan}
                    onClick={() => captureImage && handleImage(captureImage)}
                    className="btn-primary-cozy btn-lg w-full disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <Aperture className="icon-md" /> Scan &amp; analyse
                  </button>
                  {!canScan && (
                    <p className="mt-2 text-center font-nunito text-detail text-muted-foreground">
                      Add a photo{!user?.is_guest && " and confirm image rights"} to scan.
                    </p>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      )}
      <CollectConfirmDialog
        open={confirmCollect}
        onCancel={() => setConfirmCollect(false)}
        onConfirm={() => { setConfirmCollect(false); handleCollect(false); }}
      />
    </div>
  );
}
