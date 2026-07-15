import { useState, useEffect } from "react";
import { Loader2 } from "lucide-react";

const LOGS = [
  "Warming up the vision core…",
  "Studying the chassis…",
  "Matching grille & badge…",
  "Flipping through the model catalog…",
  "Mixing the cell-shade palette…",
  "Placing pixels with care…",
  "Framing your sprite…",
];

export default function ProcessingOverlay() {
  const [visible, setVisible] = useState([]);

  useEffect(() => {
    let i = 0;
    const iv = setInterval(() => {
      setVisible((v) => [...v, LOGS[i % LOGS.length]]);
      i += 1;
      if (i >= LOGS.length) clearInterval(iv);
    }, 900);
    return () => clearInterval(iv);
  }, []);

  return (
    <section data-testid="processing-overlay">
      <div className="card-cozy p-8">
        <div className="mb-5 flex items-center gap-3">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
          <p className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
            Forging your sprite…
          </p>
        </div>
        <div className="flex flex-col gap-2 font-vt323 text-lg text-muted-foreground">
          {visible.map((line, idx) => (
            <p key={idx} className="text-secondary">
              <span className="text-muted-foreground">▸</span> {line}
            </p>
          ))}
        </div>
      </div>
      <p className="mt-4 font-nunito text-sm text-muted-foreground">
        This can take 10-25 seconds while the sprite is forged.
      </p>
    </section>
  );
}
