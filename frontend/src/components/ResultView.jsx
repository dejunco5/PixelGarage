import { RotateCcw, Download, Car } from "lucide-react";

const Stat = ({ label, value }) => (
  <div className="card-cozy p-3">
    <p className="font-vt323 text-base uppercase tracking-wider text-primary">
      {label}
    </p>
    <p className="mt-1 font-fredoka text-sm font-semibold text-foreground">
      {value || "—"}
    </p>
  </div>
);

export default function ResultView({ result, onReset }) {
  const vt = (result.vehicle_type || "").toLowerCase();
  const unknown = !vt || ["none", "unknown", "n/a"].includes(vt);

  const download = () => {
    if (!result.sprite_image) return;
    const a = document.createElement("a");
    a.href = result.sprite_image;
    a.download = `${result.make}_${result.model}_sprite.png`.replace(/\s+/g, "_");
    a.click();
  };

  return (
    <section data-testid="result-view">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-vt323 text-lg uppercase tracking-widest text-secondary">
            identification complete
          </p>
          <h2
            data-testid="result-title"
            className="mt-1 font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl"
          >
            {result.make} <span className="text-primary">{result.model}</span>
          </h2>
        </div>
        <button
          data-testid="scan-another-btn"
          onClick={onReset}
          className="btn-ghost-cozy flex items-center gap-2 px-5 py-3"
        >
          <RotateCcw className="h-4 w-4" /> Scan Another
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div>
          <p className="mb-2 font-vt323 text-base uppercase tracking-widest text-muted-foreground">
            source photo
          </p>
          <div className="card-cozy overflow-hidden p-0">
            <img
              src={result.original_image}
              alt="original"
              data-testid="result-original"
              className="max-h-[380px] w-full bg-muted object-contain"
            />
          </div>
        </div>

        <div>
          <p className="mb-2 font-vt323 text-base uppercase tracking-widest text-muted-foreground">
            forged pixel sprite
          </p>
          <div className="card-cozy overflow-hidden p-0">
            {result.sprite_image ? (
              <img
                src={result.sprite_image}
                alt="sprite"
                data-testid="result-sprite"
                className="max-h-[380px] w-full bg-muted object-contain"
              />
            ) : (
              <div className="flex min-h-[300px] flex-col items-center justify-center gap-3 p-8 text-center">
                <Car className="h-10 w-10 text-muted-foreground" />
                <p className="font-vt323 text-base uppercase tracking-widest text-muted-foreground">
                  {unknown ? "No vehicle detected — sprite skipped" : "Sprite unavailable"}
                </p>
              </div>
            )}
          </div>
          {result.sprite_image && (
            <button
              data-testid="download-sprite-btn"
              onClick={download}
              className="mt-3 flex items-center gap-2 font-fredoka text-sm font-semibold text-secondary transition-opacity hover:opacity-70"
            >
              <Download className="h-4 w-4" /> Download Sprite
            </button>
          )}
        </div>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Type" value={result.vehicle_type} />
        <Stat label="Make" value={result.make} />
        <Stat label="Model" value={result.model} />
        <Stat label="Year" value={result.year} />
        <Stat label="Color" value={result.color} />
        <Stat label="Body Type" value={result.body_type} />
        <Stat label="Confidence" value={result.confidence} />
      </div>

      {result.description && (
        <p className="mt-4 rounded-xl border-l-4 border-primary bg-muted/50 py-3 pl-4 font-nunito text-sm text-foreground">
          {result.description}
        </p>
      )}
    </section>
  );
}
