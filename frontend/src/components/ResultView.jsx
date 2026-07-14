import { RotateCcw, Download, Gauge } from "lucide-react";

const Stat = ({ label, value }) => (
  <div className="border border-cyan-400/20 bg-[#0b0c10] p-3">
    <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-cyan-400">
      {label}
    </p>
    <p className="mt-1 font-display text-sm font-bold tracking-tight text-white">
      {value || "—"}
    </p>
  </div>
);

export default function ResultView({ result, onReset }) {
  const unknown = result.make?.toLowerCase() === "unknown";

  const download = () => {
    if (!result.sprite_image) return;
    const a = document.createElement("a");
    a.href = result.sprite_image;
    a.download = `${result.make}_${result.model}_sprite.png`.replace(/\s+/g, "_");
    a.click();
  };

  return (
    <section data-testid="result-view" className="fade-up">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.3em] text-[#39FF14]">
            // IDENTIFICATION COMPLETE
          </p>
          <h2
            data-testid="result-title"
            className="mt-2 font-display text-3xl font-black tracking-tighter sm:text-4xl"
          >
            {result.make}{" "}
            <span className="text-cyan-400">{result.model}</span>
          </h2>
        </div>
        <button
          data-testid="scan-another-btn"
          onClick={onReset}
          className="flex items-center gap-2 border border-cyan-400 px-5 py-3 font-mono text-xs font-bold uppercase tracking-[0.15em] text-cyan-400 transition-colors duration-150 hover:bg-cyan-400 hover:text-black"
        >
          <RotateCcw className="h-4 w-4" /> Scan Another
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Original */}
        <div>
          <p className="mb-2 font-mono text-[10px] uppercase tracking-[0.2em] text-[#4A5568]">
            source image
          </p>
          <div className="border border-cyan-400/20 bg-[#0b0c10]">
            <img
              src={result.original_image}
              alt="original"
              data-testid="result-original"
              className="max-h-[380px] w-full object-contain"
            />
          </div>
        </div>

        {/* Sprite */}
        <div>
          <p className="mb-2 font-mono text-[10px] uppercase tracking-[0.2em] text-[#4A5568]">
            forged pixel sprite
          </p>
          <div
            className="relative border border-[#ff00ff]/40 bg-[#0b0c10]"
            style={{ boxShadow: "0 0 22px rgba(255,0,255,0.12)" }}
          >
            {result.sprite_image ? (
              <img
                src={result.sprite_image}
                alt="sprite"
                data-testid="result-sprite"
                className="max-h-[380px] w-full object-contain"
                style={{ imageRendering: "auto" }}
              />
            ) : (
              <div className="flex min-h-[300px] flex-col items-center justify-center gap-3 p-8 text-center">
                <Gauge className="h-10 w-10 text-[#4A5568]" />
                <p className="font-mono text-xs uppercase tracking-widest text-[#4A5568]">
                  {unknown
                    ? "No vehicle detected — sprite skipped"
                    : "Sprite unavailable"}
                </p>
              </div>
            )}
          </div>
          {result.sprite_image && (
            <button
              data-testid="download-sprite-btn"
              onClick={download}
              className="mt-3 flex items-center gap-2 font-mono text-xs uppercase tracking-[0.15em] text-[#ff00ff] transition-opacity hover:opacity-70"
            >
              <Download className="h-4 w-4" /> Download Sprite
            </button>
          )}
        </div>
      </div>

      {/* Stats */}
      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Make" value={result.make} />
        <Stat label="Model" value={result.model} />
        <Stat label="Year" value={result.year} />
        <Stat label="Color" value={result.color} />
        <Stat label="Body Type" value={result.body_type} />
        <Stat label="Confidence" value={result.confidence} />
      </div>

      {result.description && (
        <p className="mt-4 border-l-2 border-cyan-400 pl-4 font-mono text-sm text-[#A0AAB2]">
          {result.description}
        </p>
      )}
    </section>
  );
}
