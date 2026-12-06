import { useState, useEffect } from "react";
import { Car } from "lucide-react";

const LOGS = [
  "Warming up the vision core…",
  "Studying the silhouette…",
  "Reading badges & markings…",
  "Matching against the catalog…",
  "Mixing the cell-shade palette…",
  "Placing pixels with care…",
  "Framing your sprite…",
];

export default function ProcessingOverlay() {
  const [visible, setVisible] = useState([]);
  const [progress, setProgress] = useState(6);

  useEffect(() => {
    let i = 0;
    const logIv = setInterval(() => {
      setVisible((v) => (i < LOGS.length ? [...v, LOGS[i]] : v));
      i += 1;
      if (i >= LOGS.length) clearInterval(logIv);
    }, 900);

    // Eased indeterminate progress that creeps toward ~95% and holds.
    const progIv = setInterval(() => {
      setProgress((p) => (p >= 95 ? p : p + Math.max(0.6, (95 - p) * 0.06)));
    }, 400);

    return () => {
      clearInterval(logIv);
      clearInterval(progIv);
    };
  }, []);

  return (
    <section data-testid="processing-overlay">
      <div className="card-cozy relative overflow-hidden p-8">
        <div className="mb-5 flex items-center gap-3">
          <Car className="h-7 w-7 text-primary retro-bounce" strokeWidth={2.5} />
          <p className="font-vt323 text-3xl uppercase tracking-widest text-foreground">
            Recognizing<span className="retro-dots text-primary" aria-hidden="true" />
          </p>
        </div>
        <div className="flex flex-col gap-2 font-vt323 text-lg text-muted-foreground">
          {visible.map((line) => (
            <p key={line} className="text-secondary">
              <span className="text-muted-foreground">▸</span> {line}
            </p>
          ))}
        </div>

        {/* Cozy retro progress bar along the bottom of the box */}
        <div
          data-testid="processing-progress"
          className="absolute inset-x-0 bottom-0 h-3 bg-muted"
        >
          <div
            className="h-full rounded-r-full bg-primary transition-[width] duration-500 ease-out"
            style={{
              width: `${progress}%`,
              backgroundImage:
                "repeating-linear-gradient(45deg, transparent, transparent 8px, rgba(0,0,0,0.08) 8px, rgba(0,0,0,0.08) 16px)",
            }}
          />
        </div>
      </div>
      <p className="mt-4 font-nunito text-sm text-muted-foreground">
        This can take 10-25 seconds while we identify it and render your sprite.
      </p>
    </section>
  );
}
