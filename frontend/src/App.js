import { useState, useEffect, useCallback } from "react";
import "@/App.css";
import axios from "axios";
import { Toaster, toast } from "sonner";
import { Gauge } from "lucide-react";
import CapturePanel from "@/components/CapturePanel";
import ProcessingOverlay from "@/components/ProcessingOverlay";
import ResultView from "@/components/ResultView";
import Gallery from "@/components/Gallery";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [status, setStatus] = useState("idle"); // idle | processing | done
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const loadHistory = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/history`);
      setHistory(res.data);
    } catch (e) {
      console.error("history load failed", e);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleImage = async (base64) => {
    setResult(null);
    setStatus("processing");
    const t = toast.loading("SCANNING CHASSIS // IDENTIFYING VEHICLE...");
    try {
      const res = await axios.post(`${API}/recognize`, { image_base64: base64 });
      setResult(res.data);
      setStatus("done");
      if (res.data.make?.toLowerCase() === "unknown") {
        toast.warning("NO VEHICLE DETECTED", { id: t });
      } else {
        toast.success(`IDENTIFIED: ${res.data.make} ${res.data.model}`, { id: t });
      }
      loadHistory();
    } catch (e) {
      console.error(e);
      const msg = e.response?.data?.detail || "Recognition failed. Try another image.";
      toast.error(msg, { id: t });
      setStatus("idle");
    }
  };

  const handleReset = () => {
    setResult(null);
    setStatus("idle");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleDelete = async (id) => {
    try {
      await axios.delete(`${API}/history/${id}`);
      setHistory((h) => h.filter((r) => r.id !== id));
      toast.success("RECORD PURGED");
    } catch (e) {
      toast.error("Delete failed");
    }
  };

  return (
    <div className="App grain relative min-h-screen">
      <Toaster
        theme="dark"
        position="top-right"
        toastOptions={{
          style: {
            background: "#0b0c10",
            border: "1px solid rgba(0,255,255,0.3)",
            borderRadius: 0,
            fontFamily: "JetBrains Mono, monospace",
            color: "#fff",
          },
        }}
      />

      {/* Header */}
      <header
        data-testid="app-header"
        className="sticky top-0 z-50 border-b border-cyan-400/20 bg-black/60 backdrop-blur-xl"
      >
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4 sm:px-8">
          <div className="flex items-center gap-3">
            <Gauge className="h-6 w-6 text-cyan-400 drop-shadow-[0_0_8px_rgba(0,255,255,0.6)]" />
            <span className="font-display text-lg font-black tracking-tighter sm:text-xl">
              PIXEL<span className="text-cyan-400">GARAGE</span>
            </span>
          </div>
          <span className="hidden font-mono text-xs uppercase tracking-[0.2em] text-cyan-400 sm:block">
            car sprite forge
          </span>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-6 pb-24 pt-12 sm:px-8">
        {/* Hero */}
        <section className="mb-12">
          <p className="mb-4 font-mono text-xs uppercase tracking-[0.3em] text-magenta-400" style={{ color: "#ff00ff" }}>
            // AI VEHICLE RECOGNITION + SPRITE SYNTHESIS
          </p>
          <h1 className="font-display text-4xl font-black leading-[0.95] tracking-tighter sm:text-5xl lg:text-6xl">
            SNAP A CAR.
            <br />
            <span className="text-cyan-400 drop-shadow-[0_0_16px_rgba(0,255,255,0.35)]">
              FORGE ITS SPRITE.
            </span>
          </h1>
          <p className="mt-6 max-w-xl font-mono text-sm leading-relaxed text-[#A0AAB2]">
            Upload or capture any vehicle. Our engine identifies the exact make &
            model, then renders a clean, HD cell-shaded pixel art sprite.
          </p>
        </section>

        {/* Capture / Result */}
        {status === "done" && result ? (
          <ResultView result={result} onReset={handleReset} />
        ) : status === "processing" ? (
          <ProcessingOverlay />
        ) : (
          <CapturePanel onImage={handleImage} />
        )}

        {/* Gallery */}
        <Gallery items={history} onDelete={handleDelete} />
      </main>

      <footer className="relative z-10 border-t border-cyan-400/10 py-6 text-center font-mono text-xs uppercase tracking-[0.2em] text-[#4A5568]">
        pixelgarage // powered by gemini vision + nano banana
      </footer>
    </div>
  );
}

export default App;
