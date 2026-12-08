import { useState, useEffect, useCallback } from "react";
import { Copy, Check, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";

// Owner/admin tool: shows the EXACT per-style artwork prompt the image model
// receives, for a sample vehicle. No generation, no Gemini credits spent.
export default function StylePromptTab() {
  const [styles, setStyles] = useState([]);
  const [style, setStyle] = useState("pixel_art");
  const [bgMode, setBgMode] = useState("default");
  const [hasPlate, setHasPlate] = useState(true);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data: d } = await api.get(
        `/admin/style-prompt-preview?style=${style}&bg_mode=${bgMode}&has_plate=${hasPlate}`
      );
      setData(d);
      if (d.styles?.length) setStyles(d.styles);
    } catch {
      toast.error("Couldn't load the prompt preview.");
    } finally {
      setLoading(false);
    }
  }, [style, bgMode, hasPlate]);

  useEffect(() => { load(); }, [load]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(data?.prompt || "");
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch { /* ignore */ }
  };

  const styleList = styles.length ? styles : [{ id: style, label: style }];

  return (
    <div data-testid="admin-art-styles" className="space-y-5">
      <div>
        <h2 className="font-fredoka text-xl font-bold text-foreground">Art style prompt preview</h2>
        <p className="mt-1 font-nunito text-sm text-muted-foreground">
          The exact prompt sent to the image model for each art style, for a sample{" "}
          {data?.sample_vehicle || "vehicle"}. No image is generated and no Gemini credits are used.
        </p>
      </div>

      <div className="flex flex-wrap gap-2" data-testid="preview-style-row">
        {styleList.map((s) => (
          <button
            key={s.id}
            type="button"
            data-testid={`preview-style-${s.id}`}
            onClick={() => setStyle(s.id)}
            className={`rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
              style === s.id ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            {s.label}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-4">
        <div className="flex rounded-xl border-2 border-border bg-card p-1" data-testid="preview-bg-toggle">
          {["default", "photo"].map((m) => (
            <button
              key={m}
              type="button"
              data-testid={`preview-bg-${m}`}
              onClick={() => setBgMode(m)}
              className={`rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                bgMode === m ? "bg-primary text-primary-foreground" : "text-muted-foreground"
              }`}
            >
              {m === "photo" ? "From photo bg" : "Default bg"}
            </button>
          ))}
        </div>
        <label className="flex cursor-pointer items-center gap-2 font-nunito text-sm text-foreground">
          <input
            type="checkbox"
            data-testid="preview-has-plate"
            checked={hasPlate}
            onChange={(e) => setHasPlate(e.target.checked)}
            className="h-4 w-4 accent-[hsl(var(--primary))]"
          />
          Has licence plate
        </label>
      </div>

      {data && (
        <div className="space-y-3">
          <div className="rounded-xl border-2 border-border bg-card p-3">
            <p className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">System persona</p>
            <p data-testid="preview-system" className="mt-1 font-nunito text-sm text-foreground">{data.system}</p>
          </div>
          <div className="rounded-xl border-2 border-border bg-card">
            <div className="flex items-center justify-between border-b-2 border-border px-3 py-2">
              <p className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
                Prompt ({data.prompt?.length || 0} chars)
              </p>
              <button
                type="button"
                data-testid="preview-copy"
                onClick={copy}
                className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-primary"
              >
                {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />} {copied ? "Copied" : "Copy"}
              </button>
            </div>
            <pre
              data-testid="preview-prompt"
              className="max-h-[52vh] overflow-auto whitespace-pre-wrap p-3 font-mono text-xs leading-relaxed text-foreground"
            >
              {data.prompt}
            </pre>
          </div>
        </div>
      )}

      {loading && (
        <div className="flex items-center gap-2 font-nunito text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading…
        </div>
      )}
    </div>
  );
}
