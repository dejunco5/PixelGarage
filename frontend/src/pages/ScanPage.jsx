import { useState } from "react";
import { toast } from "sonner";
import api from "@/lib/api";
import CapturePanel from "@/components/CapturePanel";
import ProcessingOverlay from "@/components/ProcessingOverlay";
import ResultView from "@/components/ResultView";
import LocationPicker from "@/components/LocationPicker";

export default function ScanPage() {
  const [status, setStatus] = useState("idle"); // idle | processing | done
  const [result, setResult] = useState(null);

  // Location state (optional).
  const [locEnabled, setLocEnabled] = useState(false);
  const [location, setLocation] = useState(null);
  const [precision, setPrecision] = useState("exact");

  const handleImage = async (base64) => {
    setResult(null);
    setStatus("processing");
    const t = toast.loading("SCANNING CHASSIS // IDENTIFYING VEHICLE...");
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
      const vt = (data.record.vehicle_type || "").toLowerCase();
      const detected = vt && !["none", "unknown", "n/a", ""].includes(vt);
      if (!detected) {
        toast.warning("NO VEHICLE DETECTED", { id: t });
      } else {
        toast.success(`IDENTIFIED: ${data.record.make} ${data.record.model}`, { id: t });
      }
      (data.new_badges || []).forEach((b, i) => {
        setTimeout(() => {
          toast.success(`BADGE UNLOCKED: ${b.name}`, {
            description: b.description,
            duration: 6000,
          });
        }, 600 * (i + 1));
      });
    } catch (e) {
      const msg = e.response?.data?.detail || "Recognition failed. Try another image.";
      toast.error(typeof msg === "string" ? msg : "Recognition failed.", { id: t });
      setStatus("idle");
    }
  };

  const handleReset = () => {
    setResult(null);
    setStatus("idle");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div data-testid="scan-page">
      <section className="mb-10">
        <p className="mb-3 font-vt323 text-lg uppercase tracking-widest text-secondary">
          AI vehicle recognition + sprite synthesis
        </p>
        <h1 className="font-fredoka text-4xl font-bold leading-tight tracking-tight text-foreground sm:text-5xl lg:text-6xl">
          Snap any ride.{" "}
          <span className="text-primary">Forge its sprite.</span>
        </h1>
        <p className="mt-5 max-w-xl font-nunito text-base leading-relaxed text-muted-foreground">
          Cars, motorcycles, planes, trains, boats, tractors &amp; more — we
          identify the make &amp; model, render a clean HD cell-shaded sprite,
          and add it to your garage.
        </p>
      </section>

      {status === "done" && result ? (
        <ResultView result={result} onReset={handleReset} />
      ) : status === "processing" ? (
        <ProcessingOverlay />
      ) : (
        <>
          <CapturePanel onImage={handleImage} />
          <LocationPicker
            location={location}
            setLocation={setLocation}
            precision={precision}
            setPrecision={setPrecision}
            enabled={locEnabled}
            setEnabled={setLocEnabled}
          />
        </>
      )}
    </div>
  );
}
