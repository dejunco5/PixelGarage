import { useState, useEffect } from "react";

const LOGS = [
  "INITIALIZING VISION CORE...",
  "ANALYZING CHASSIS GEOMETRY...",
  "MATCHING GRILLE + BADGE SIGNATURE...",
  "CROSS-REFERENCING MODEL DATABASE...",
  "APPLYING CELL-SHADED MATRIX...",
  "QUANTIZING PIXEL PALETTE...",
  "RENDERING HD SPRITE...",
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
    <section data-testid="processing-overlay" className="fade-up">
      <div className="relative scanlines overflow-hidden border border-cyan-400/40 bg-[#0b0c10]">
        <div className="scan-laser" />
        <div className="flex min-h-[340px] flex-col justify-center gap-2 p-8 font-mono text-sm">
          <p className="mb-4 font-display text-2xl font-black tracking-tighter text-cyan-400">
            PROCESSING<span className="blink">_</span>
          </p>
          {visible.map((line, idx) => (
            <p key={idx} className="fade-up text-[#39FF14]">
              <span className="text-[#4A5568]">&gt;</span> {line}
            </p>
          ))}
        </div>
      </div>
      <p className="mt-4 font-mono text-xs uppercase tracking-[0.2em] text-[#4A5568]">
        This can take 10-25 seconds while the sprite is forged.
      </p>
    </section>
  );
}
