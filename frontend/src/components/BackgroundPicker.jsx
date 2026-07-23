import { useState, useEffect } from "react";
import { HexColorPicker } from "react-colorful";
import { Square, Palette, Blend, Sparkles, Image as ImageIcon, Camera, PartyPopper, Flame } from "lucide-react";
import { getRecentColors, getRecentGradients } from "@/lib/bgRecents";
import api from "@/lib/api";

// Presets — keys MUST match backend services/backgrounds.py.
const SETTINGS = [
  { key: "coastal_road", label: "Coastal road" },
  { key: "city_night", label: "City at night" },
  { key: "mountain_pass", label: "Mountain pass" },
  { key: "desert_highway", label: "Desert highway" },
  { key: "racetrack", label: "Racetrack" },
  { key: "showroom", label: "Showroom" },
  { key: "forest_road", label: "Forest road" },
  { key: "parking_garage", label: "Parking garage" },
  { key: "gas_station", label: "Gas station" },
  { key: "industrial", label: "Industrial" },
  { key: "alpine_village", label: "Alpine village" },
  { key: "countryside", label: "Countryside" },
];
const VIBES = [
  { key: "golden_hour", label: "Golden hour" },
  { key: "neon", label: "Neon" },
  { key: "moody", label: "Moody" },
  { key: "vintage_film", label: "Vintage film" },
  { key: "studio", label: "Studio" },
  { key: "snowy", label: "Snowy" },
  { key: "blue_hour", label: "Blue hour" },
  { key: "rainy", label: "Rainy" },
  { key: "foggy", label: "Foggy" },
  { key: "autumn", label: "Autumn" },
  { key: "cyberpunk_rain", label: "Cyberpunk rain" },
];
const MODES = [
  { key: "default", label: "Default", Icon: Square },
  { key: "color", label: "Color", Icon: Palette },
  { key: "gradient", label: "Gradient", Icon: Blend },
  { key: "scene", label: "AI Scene", Icon: Sparkles },
  { key: "photo", label: "From Photo", Icon: Camera },
];
const HEX_RE = /^#[0-9a-fA-F]{6}$/;
const MAX_PROMPT = 200;

const Chip = ({ active, onClick, children, testid }) => (
  <button
    type="button"
    data-testid={testid}
    onClick={onClick}
    className={`rounded-full border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
      active
        ? "border-primary bg-primary/15 text-primary"
        : "border-border bg-card text-muted-foreground hover:bg-muted"
    }`}
  >
    {children}
  </button>
);

export default function BackgroundPicker({ value, onChange }) {
  const mode = value?.mode || "default";
  // Local editing state so switching tabs keeps each mode's last values.
  const [color, setColor] = useState(value?.color || "#5823CD");
  const [gTop, setGTop] = useState(value?.color_top || "#5823CD");
  const [gBottom, setGBottom] = useState(value?.color_bottom || "#0EA5E9");
  const [gStop, setGStop] = useState("top"); // which gradient stop the wheel edits
  const [setting, setSetting] = useState(value?.setting || null);
  const [vibe, setVibe] = useState(value?.vibe || null);
  const [prompt, setPrompt] = useState(value?.prompt || "");
  const [recentColors] = useState(getRecentColors);
  const [recentGrads] = useState(getRecentGradients);
  const [activeHoliday, setActiveHoliday] = useState(null);
  const [popular, setPopular] = useState([]);

  useEffect(() => {
    let ok = true;
    api
      .get("/backgrounds/active-holiday")
      .then((r) => ok && setActiveHoliday(r.data?.holiday || null))
      .catch(() => {});
    api
      .get("/backgrounds/popular")
      .then((r) => ok && setPopular(r.data?.presets || []))
      .catch(() => {});
    return () => {
      ok = false;
    };
  }, []);

  const settingLabel = (k) => SETTINGS.find((s) => s.key === k)?.label;
  const vibeLabel = (k) => VIBES.find((v) => v.key === k)?.label;
  const presetLabel = (p) => [settingLabel(p.setting), vibeLabel(p.vibe)].filter(Boolean).join(" · ");

  const pick = (m) => {
    if (m === "default") onChange({ mode: "default" });
    else if (m === "color") onChange({ mode: "color", color });
    else if (m === "gradient") onChange({ mode: "gradient", color_top: gTop, color_bottom: gBottom });
    else if (m === "photo") onChange({ mode: "photo" });
    else onChange({ mode: "scene", setting, vibe, prompt });
  };

  const setColorVal = (c) => {
    setColor(c);
    onChange({ mode: "color", color: c });
  };
  const setGradientStop = (c) => {
    if (gStop === "top") {
      setGTop(c);
      onChange({ mode: "gradient", color_top: c, color_bottom: gBottom });
    } else {
      setGBottom(c);
      onChange({ mode: "gradient", color_top: gTop, color_bottom: c });
    }
  };
  const applyRecentGradient = (g) => {
    setGTop(g.top);
    setGBottom(g.bottom);
    onChange({ mode: "gradient", color_top: g.top, color_bottom: g.bottom });
  };
  const updateScene = (patch) => {
    const next = { setting, vibe, prompt, ...patch };
    setSetting(next.setting);
    setVibe(next.vibe);
    setPrompt(next.prompt);
    onChange({ mode: "scene", ...next });
  };

  const previewStyle =
    mode === "color"
      ? { background: color }
      : mode === "gradient"
      ? { background: `linear-gradient(to bottom, ${gTop}, ${gBottom})` }
      : mode === "scene"
      ? { background: "linear-gradient(135deg, #1f2937, #0ea5e9 120%)" }
      : mode === "photo"
      ? { background: "linear-gradient(135deg, #334155, #f59e0b 130%)" }
      : { background: "linear-gradient(180deg, #e9e9ee, #d7d7de)" };

  return (
    <div data-testid="background-picker" className="card-cozy mt-6 p-5">
      <div className="mb-3 flex items-center gap-2">
        <ImageIcon className="h-4 w-4 text-primary" />
        <h3 className="font-fredoka text-sm font-bold text-foreground">Sprite background</h3>
        <span className="font-nunito text-xs text-muted-foreground">— choose before you scan</span>
      </div>

      {/* Mode tabs */}
      <div className="flex flex-wrap gap-2">
        {MODES.map(({ key, label, Icon }) => (
          <button
            key={key}
            type="button"
            data-testid={`bg-mode-${key}`}
            onClick={() => pick(key)}
            className={`flex items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
              mode === key
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <Icon className="h-4 w-4" /> {label}
          </button>
        ))}
      </div>

      {/* Live preview */}
      <div className="mt-4 flex items-center gap-4">
        <div
          data-testid="bg-preview"
          className="relative h-16 w-16 shrink-0 overflow-hidden rounded-xl border-2 border-border"
          style={previewStyle}
        >
          <Square className="absolute inset-0 m-auto h-7 w-7 text-white/70 drop-shadow" />
        </div>
        <p className="font-nunito text-xs text-muted-foreground">
          {mode === "default" && "Renders on the classic neutral studio background."}
          {mode === "color" && "Your sprite is generated on this solid color, with a scrim so it stays crisp."}
          {mode === "gradient" && "A vertical gradient background, generated with your sprite."}
          {mode === "scene" && "The AI places your vehicle in a scene at a realistic scale."}
          {mode === "photo" && "The AI recreates the environment from your photo as a matching pixel-art scene."}
        </p>
      </div>

      {/* Color */}
      {mode === "color" && (
        <div className="mt-4 flex flex-col items-start gap-3 sm:flex-row">
          <div className="pg-colorwheel">
            <HexColorPicker color={color} onChange={setColorVal} />
          </div>
          <div className="flex flex-col gap-3">
            <label className="flex items-center gap-2 font-fredoka text-xs font-semibold text-muted-foreground">
              HEX
              <input
                data-testid="bg-color-hex"
                value={color}
                onChange={(e) => {
                  const v = e.target.value;
                  setColor(v);
                  if (HEX_RE.test(v)) setColorVal(v);
                }}
                maxLength={7}
                className="w-28 rounded-lg border-2 border-border bg-card px-2 py-1 font-mono text-sm uppercase text-foreground outline-none focus:border-primary"
              />
            </label>
            {recentColors.length > 0 && (
              <div data-testid="bg-recent-colors">
                <p className="mb-1.5 font-vt323 text-xs uppercase tracking-widest text-muted-foreground">Recent</p>
                <div className="flex flex-wrap gap-2">
                  {recentColors.map((c) => (
                    <button
                      key={c}
                      type="button"
                      data-testid={`bg-recent-color-${c.replace("#", "")}`}
                      onClick={() => setColorVal(c)}
                      title={c}
                      className="h-7 w-7 rounded-lg border-2 border-border transition-transform hover:scale-110"
                      style={{ background: c }}
                    />
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Gradient */}
      {mode === "gradient" && (
        <div className="mt-4 flex flex-col items-start gap-3 sm:flex-row">
          <div className="pg-colorwheel">
            <HexColorPicker color={gStop === "top" ? gTop : gBottom} onChange={setGradientStop} />
          </div>
          <div className="flex flex-col gap-2">
            <button
              type="button"
              data-testid="bg-gradient-top"
              onClick={() => setGStop("top")}
              className={`flex items-center gap-2 rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-semibold ${
                gStop === "top" ? "border-primary" : "border-border"
              }`}
            >
              <span className="h-4 w-4 rounded border border-border" style={{ background: gTop }} /> Top {gTop}
            </button>
            <button
              type="button"
              data-testid="bg-gradient-bottom"
              onClick={() => setGStop("bottom")}
              className={`flex items-center gap-2 rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-semibold ${
                gStop === "bottom" ? "border-primary" : "border-border"
              }`}
            >
              <span className="h-4 w-4 rounded border border-border" style={{ background: gBottom }} /> Bottom {gBottom}
            </button>
            {recentGrads.length > 0 && (
              <div data-testid="bg-recent-gradients" className="mt-1">
                <p className="mb-1.5 font-vt323 text-xs uppercase tracking-widest text-muted-foreground">Recent</p>
                <div className="flex flex-wrap gap-2">
                  {recentGrads.map((g, i) => (
                    <button
                      key={`${g.top}-${g.bottom}-${i}`}
                      type="button"
                      data-testid={`bg-recent-gradient-${i}`}
                      onClick={() => applyRecentGradient(g)}
                      title={`${g.top} → ${g.bottom}`}
                      className="h-7 w-7 rounded-lg border-2 border-border transition-transform hover:scale-110"
                      style={{ background: `linear-gradient(to bottom, ${g.top}, ${g.bottom})` }}
                    />
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Scene */}
      {mode === "scene" && (
        <div className="mt-4 space-y-4">
          {popular.length > 0 && (
            <div>
              <p className="mb-2 flex items-center gap-1.5 font-vt323 text-sm uppercase tracking-widest text-secondary">
                <Flame className="h-3.5 w-3.5" /> Popular
              </p>
              <div className="flex flex-wrap gap-2">
                {popular.map((p) => {
                  const active = (setting || null) === (p.setting || null) && (vibe || null) === (p.vibe || null);
                  return (
                    <button
                      key={`${p.setting || ""}-${p.vibe || ""}`}
                      type="button"
                      data-testid={`bg-popular-${p.setting || "none"}-${p.vibe || "none"}`}
                      onClick={() => updateScene({ setting: p.setting || null, vibe: p.vibe || null })}
                      className={`flex items-center gap-1.5 rounded-full border-2 border-b-4 px-3 py-1.5 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
                        active
                          ? "border-primary bg-primary text-primary-foreground"
                          : "border-border bg-card text-foreground hover:bg-muted"
                      }`}
                    >
                      {presetLabel(p)}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
          <div>
            <p className="mb-2 font-vt323 text-sm uppercase tracking-widest text-secondary">Setting</p>
            <div className="flex flex-wrap gap-2">
              {SETTINGS.map((s) => (
                <Chip
                  key={s.key}
                  testid={`bg-setting-${s.key}`}
                  active={setting === s.key}
                  onClick={() => updateScene({ setting: setting === s.key ? null : s.key })}
                >
                  {s.label}
                </Chip>
              ))}
            </div>
          </div>
          <div>
            <p className="mb-2 font-vt323 text-sm uppercase tracking-widest text-secondary">Vibe</p>
            <div className="flex flex-wrap gap-2">
              {VIBES.map((v) => (
                <Chip
                  key={v.key}
                  testid={`bg-vibe-${v.key}`}
                  active={vibe === v.key}
                  onClick={() => updateScene({ vibe: vibe === v.key ? null : v.key })}
                >
                  {v.label}
                </Chip>
              ))}
              {activeHoliday && (
                <button
                  type="button"
                  data-testid="bg-vibe-holiday"
                  onClick={() => updateScene({ vibe: vibe === "holiday" ? null : "holiday" })}
                  className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                    vibe === "holiday"
                      ? "border-secondary bg-secondary/15 text-secondary"
                      : "border-secondary/60 bg-card text-secondary hover:bg-secondary/10"
                  }`}
                >
                  <PartyPopper className="h-3.5 w-3.5" /> {activeHoliday.label}
                </button>
              )}
            </div>
          </div>
          <div>
            <label
              htmlFor="bg-scene-prompt"
              className="mb-2 block font-vt323 text-sm uppercase tracking-widest text-secondary"
            >
              Or describe your own scene (optional)
            </label>
            <textarea
              id="bg-scene-prompt"
              data-testid="bg-scene-prompt"
              value={prompt}
              onChange={(e) => updateScene({ prompt: e.target.value.slice(0, MAX_PROMPT) })}
              rows={2}
              maxLength={MAX_PROMPT}
              placeholder="e.g. parked outside a neon-lit diner in the rain"
              className="w-full resize-y rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm text-foreground outline-none focus:border-primary"
            />
            <p className="mt-1 text-right font-nunito text-[11px] text-muted-foreground">
              {prompt.length}/{MAX_PROMPT} · checked for safety before generating
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
