import { useState, useEffect, useRef } from "react";
import { HexColorPicker } from "react-colorful";
import {
  Square, Palette, Blend, Sparkles, Camera, Grid3x3, Contrast, CreditCard,
  PartyPopper, Flame, Wand2, ChevronDown, Pencil, Type, Images,
} from "lucide-react";
import { getRecentColors, getRecentGradients } from "@/lib/bgRecents";
import api from "@/lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription } from "@/components/ui/drawer";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";

// Keys MUST match backend services/backgrounds.py.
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
const PATTERNS = [
  { key: "carbon_fiber", label: "Carbon fiber", style: { background: "repeating-linear-gradient(45deg,#2f2f2f 0 6px,#151515 6px 12px)" } },
  { key: "checkered_flag", label: "Checkered", style: { background: "repeating-conic-gradient(#111 0% 25%, #fff 0% 50%)", backgroundSize: "20px 20px" } },
  { key: "halftone", label: "Halftone", style: { background: "radial-gradient(#e2744f 30%, transparent 32%)", backgroundColor: "#fbeed9", backgroundSize: "10px 10px" } },
  { key: "retro_grid", label: "Retro grid", style: { background: "linear-gradient(#ff2db0 1px,transparent 1px), linear-gradient(90deg,#ff2db0 1px,transparent 1px)", backgroundColor: "#1a0b2e", backgroundSize: "12px 12px" } },
  { key: "camo", label: "Camo", style: { background: "radial-gradient(circle at 20% 30%, #5a6b3a 20%, transparent 22%), radial-gradient(circle at 70% 60%, #3a4a25 18%, transparent 20%), radial-gradient(circle at 45% 80%, #7a8a52 16%, transparent 18%)", backgroundColor: "#8a9a62" } },
  { key: "blueprint", label: "Blueprint", style: { background: "linear-gradient(#cfe0ff 1px,transparent 1px), linear-gradient(90deg,#cfe0ff 1px,transparent 1px)", backgroundColor: "#0a3d91", backgroundSize: "12px 12px" } },
];
const DUOTONES = [
  { key: "synthwave", label: "Synthwave", css: "linear-gradient(135deg,#2b0c54,#ff6ec7)" },
  { key: "blueprint", label: "Blueprint", css: "linear-gradient(135deg,#081a4a,#c8e1ff)" },
  { key: "sepia", label: "Sepia", css: "linear-gradient(135deg,#362412,#f5e2be)" },
  { key: "noir", label: "Noir", css: "linear-gradient(135deg,#0c0c10,#eeeef4)" },
];
const TOD = [{ key: "day", label: "Day" }, { key: "dusk", label: "Dusk" }, { key: "night", label: "Night" }];
const WEATHER = [{ key: "rain", label: "Rain" }, { key: "snow", label: "Snow" }, { key: "fog", label: "Fog" }];
const BG_MODES = [
  { key: "default", label: "Default", Icon: Square },
  { key: "color", label: "Color", Icon: Palette },
  { key: "gradient", label: "Gradient", Icon: Blend },
  { key: "pattern", label: "Pattern", Icon: Grid3x3 },
  { key: "scene", label: "Scenes", Icon: Sparkles },
  { key: "custom", label: "Custom", Icon: Type },
  { key: "photo", label: "From Photo", Icon: Camera },
  { key: "ref_scene", label: "From reference", Icon: Images },
];
const FINISHES = [
  { key: "none", label: "None", Icon: Square },
  { key: "duotone", label: "Duotone", Icon: Contrast },
  { key: "card", label: "Card", Icon: CreditCard },
];
const MAX_PROMPT = 200;
const MODE_LABEL = Object.fromEntries(BG_MODES.map((m) => [m.key, m.label]));

const Chip = ({ active, onClick, children, testid }) => (
  <button
    type="button"
    data-testid={testid}
    onClick={onClick}
    className={`rounded-full border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
      active ? "border-primary bg-primary/15 text-primary" : "border-border bg-card text-muted-foreground hover:bg-muted"
    }`}
  >
    {children}
  </button>
);

const Tile = ({ active, onClick, testid, label, style, img }) => (
  <button
    type="button"
    data-testid={testid}
    onClick={onClick}
    className={`group relative overflow-hidden rounded-xl border-2 border-b-4 transition-transform active:translate-y-0.5 active:border-b-2 ${
      active ? "border-primary ring-2 ring-primary" : "border-border hover:-translate-y-0.5"
    }`}
  >
    <div className="aspect-[4/3] w-full" style={style}>
      {img && <img src={img} alt={label} loading="lazy" className="h-full w-full object-cover" />}
    </div>
    <span className="absolute inset-x-0 bottom-0 truncate bg-background/85 px-1.5 py-1 text-center font-fredoka text-[10px] font-semibold text-foreground">
      {label}
    </span>
  </button>
);

export default function BackgroundPicker({ value, onChange, hasStyleRef = false }) {
  const [open, setOpen] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);
  const [isDesktop, setIsDesktop] = useState(
    () => typeof window !== "undefined" && window.matchMedia("(min-width: 768px)").matches
  );

  const [mode, setMode] = useState(value?.mode || "default");
  const [color, setColor] = useState(value?.color || "#5823CD");
  const [gTop, setGTop] = useState(value?.color_top || "#5823CD");
  const [gBottom, setGBottom] = useState(value?.color_bottom || "#0EA5E9");
  const [gStop, setGStop] = useState("top");
  const [pattern, setPattern] = useState(value?.pattern || "carbon_fiber");
  const [setting, setSetting] = useState(value?.setting || null);
  const [vibe, setVibe] = useState(value?.vibe || null);
  const [prompt, setPrompt] = useState(value?.prompt || "");
  const [tod, setTod] = useState(value?.tod || null);
  const [weather, setWeather] = useState(value?.weather || null);
  const [finish, setFinish] = useState(value?.finish || "none");
  const [palette, setPalette] = useState(value?.palette || "synthwave");
  const [recentColors] = useState(getRecentColors);
  const [recentGrads] = useState(getRecentGradients);
  const [activeHoliday, setActiveHoliday] = useState(null);
  const [popular, setPopular] = useState([]);

  useEffect(() => {
    const mq = window.matchMedia("(min-width: 768px)");
    const h = (e) => setIsDesktop(e.matches);
    mq.addEventListener("change", h);
    return () => mq.removeEventListener("change", h);
  }, []);

  useEffect(() => {
    let ok = true;
    api.get("/backgrounds/active-holiday").then((r) => ok && setActiveHoliday(r.data?.holiday || null)).catch(() => {});
    api.get("/backgrounds/popular").then((r) => ok && setPopular(r.data?.presets || [])).catch(() => {});
    return () => { ok = false; };
  }, []);

  const buildValue = () => {
    const fin = finish === "duotone" ? { finish: "duotone", palette } : finish === "card" ? { finish: "card" } : { finish: "none" };
    if (mode === "color") return { mode: "color", color, ...fin };
    if (mode === "gradient") return { mode: "gradient", color_top: gTop, color_bottom: gBottom, ...fin };
    if (mode === "pattern") return { mode: "pattern", pattern, ...fin };
    if (mode === "custom") return { mode: "custom", prompt, ...fin };
    if (mode === "photo") return { mode: "photo", ...fin };
    if (mode === "ref_scene") return { mode: "ref_scene", ...fin };
    if (mode === "scene") return { mode: "scene", setting, vibe, tod, weather, ...fin };
    return { mode: "default", ...fin };
  };

  // If the style reference is removed while "From reference" is selected, fall back.
  useEffect(() => {
    if (!hasStyleRef && mode === "ref_scene") setMode("default");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hasStyleRef]);

  const visibleModes = hasStyleRef ? BG_MODES : BG_MODES.filter((m) => m.key !== "ref_scene");

  const firstRef = useRef(true);
  useEffect(() => {
    if (firstRef.current) { firstRef.current = false; return; }
    onChange(buildValue());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, color, gTop, gBottom, pattern, setting, vibe, prompt, tod, weather, finish, palette]);

  const surpriseMe = () => {
    setSetting(SETTINGS[Math.floor(Math.random() * SETTINGS.length)].key);
    setVibe(VIBES[Math.floor(Math.random() * VIBES.length)].key);
  };
  const settingLabel = (k) => SETTINGS.find((s) => s.key === k)?.label;
  const vibeLabel = (k) => VIBES.find((v) => v.key === k)?.label;
  const presetLabel = (p) => [settingLabel(p.setting), vibeLabel(p.vibe)].filter(Boolean).join(" · ");

  const summary =
    MODE_LABEL[mode] + (finish === "duotone" ? " · Duotone" : finish === "card" ? " · Card" : "");
  const triggerStyle =
    mode === "color" ? { background: color }
    : mode === "gradient" ? { background: `linear-gradient(to bottom, ${gTop}, ${gBottom})` }
    : mode === "pattern" ? (PATTERNS.find((p) => p.key === pattern)?.style || {})
    : mode === "scene" ? { background: "linear-gradient(135deg, #1f2937, #0ea5e9 120%)" }
    : mode === "custom" ? { background: "linear-gradient(135deg, #e2744f, #5823cd 130%)" }
    : mode === "photo" ? { background: "linear-gradient(135deg, #334155, #f59e0b 130%)" }
    : mode === "ref_scene" ? { background: "linear-gradient(135deg, #0f766e, #e2744f 130%)" }
    : { background: "linear-gradient(180deg, #e9e9ee, #d7d7de)" };

  const body = (
    <div className="space-y-6">
      {/* BACKGROUND */}
      <div>
        <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">1 · Background</p>
        <Tabs value={mode} onValueChange={setMode}>
          <TabsList className="flex h-auto flex-wrap justify-start gap-2 bg-transparent p-0">
            {visibleModes.map(({ key, label, Icon }) => (
              <TabsTrigger
                key={key}
                value={key}
                data-testid={`bg-mode-${key}`}
                className="flex items-center gap-1.5 rounded-xl border-2 border-b-4 border-border bg-card px-3 py-2 font-fredoka text-xs font-semibold text-muted-foreground data-[state=active]:border-primary data-[state=active]:bg-primary data-[state=active]:text-primary-foreground"
              >
                <Icon className="h-4 w-4" /> {label}
              </TabsTrigger>
            ))}
          </TabsList>

          <TabsContent value="default" className="mt-4">
            <p className="font-nunito text-xs text-muted-foreground">The classic neutral studio background.</p>
          </TabsContent>

          <TabsContent value="color" className="mt-4">
            <div className="flex flex-col items-start gap-3 sm:flex-row">
              <div className="pg-colorwheel"><HexColorPicker color={color} onChange={setColor} /></div>
              <div className="flex flex-col gap-3">
                <label className="flex items-center gap-2 font-fredoka text-xs font-semibold text-muted-foreground">
                  HEX
                  <input
                    data-testid="bg-color-hex"
                    value={color}
                    onChange={(e) => setColor(e.target.value)}
                    maxLength={7}
                    className="w-28 rounded-lg border-2 border-border bg-card px-2 py-1 font-mono text-sm uppercase text-foreground outline-none focus:border-primary"
                  />
                </label>
                {recentColors.length > 0 && (
                  <div data-testid="bg-recent-colors">
                    <p className="mb-1.5 font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Recent</p>
                    <div className="flex flex-wrap gap-2">
                      {recentColors.map((c) => (
                        <button key={c} type="button" data-testid={`bg-recent-color-${c.replace("#", "")}`}
                          onClick={() => setColor(c)} title={c}
                          className="h-7 w-7 rounded-lg border-2 border-border transition-transform hover:scale-110" style={{ background: c }} />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </TabsContent>

          <TabsContent value="gradient" className="mt-4">
            <div className="flex flex-col items-start gap-3 sm:flex-row">
              <div className="pg-colorwheel">
                <HexColorPicker color={gStop === "top" ? gTop : gBottom} onChange={(c) => (gStop === "top" ? setGTop(c) : setGBottom(c))} />
              </div>
              <div className="flex flex-col gap-2">
                <button type="button" data-testid="bg-gradient-top" onClick={() => setGStop("top")}
                  className={`flex items-center gap-2 rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-semibold ${gStop === "top" ? "border-primary" : "border-border"}`}>
                  <span className="h-4 w-4 rounded border border-border" style={{ background: gTop }} /> Top {gTop}
                </button>
                <button type="button" data-testid="bg-gradient-bottom" onClick={() => setGStop("bottom")}
                  className={`flex items-center gap-2 rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-semibold ${gStop === "bottom" ? "border-primary" : "border-border"}`}>
                  <span className="h-4 w-4 rounded border border-border" style={{ background: gBottom }} /> Bottom {gBottom}
                </button>
                {recentGrads.length > 0 && (
                  <div data-testid="bg-recent-gradients" className="mt-1">
                    <p className="mb-1.5 font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Recent</p>
                    <div className="flex flex-wrap gap-2">
                      {recentGrads.map((g, i) => (
                        <button key={`${g.top}-${g.bottom}-${i}`} type="button" data-testid={`bg-recent-gradient-${i}`}
                          onClick={() => { setGTop(g.top); setGBottom(g.bottom); }} title={`${g.top} → ${g.bottom}`}
                          className="h-7 w-7 rounded-lg border-2 border-border transition-transform hover:scale-110"
                          style={{ background: `linear-gradient(to bottom, ${g.top}, ${g.bottom})` }} />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </TabsContent>

          <TabsContent value="pattern" className="mt-4">
            <div className="grid grid-cols-3 gap-3 sm:grid-cols-4">
              {PATTERNS.map((p) => (
                <Tile key={p.key} testid={`bg-pattern-${p.key}`} active={pattern === p.key}
                  onClick={() => setPattern(p.key)} label={p.label} style={p.style} />
              ))}
            </div>
          </TabsContent>

          <TabsContent value="photo" className="mt-4">
            <p className="font-nunito text-xs text-muted-foreground">
              The AI recreates the environment from your photo to match your chosen art style.
            </p>
          </TabsContent>

          <TabsContent value="ref_scene" className="mt-4">
            <p className="font-nunito text-xs text-muted-foreground">
              The AI recreates the <span className="font-semibold text-foreground">setting from your reference image</span> as the background, redrawn in your chosen art style. Your vehicle still comes from your own photo. The reference is checked for safety before generating.
            </p>
          </TabsContent>

          <TabsContent value="scene" className="mt-4 space-y-4">
            {popular.length > 0 && (
              <div>
                <p className="mb-2 flex items-center gap-1.5 font-vt323 text-[13px] uppercase tracking-widest text-secondary"><Flame className="h-3.5 w-3.5" /> Popular</p>
                <div className="flex flex-wrap gap-2">
                  {popular.map((p) => {
                    const active = (setting || null) === (p.setting || null) && (vibe || null) === (p.vibe || null);
                    return (
                      <button key={`${p.setting || ""}-${p.vibe || ""}`} type="button"
                        data-testid={`bg-popular-${p.setting || "none"}-${p.vibe || "none"}`}
                        onClick={() => { setSetting(p.setting || null); setVibe(p.vibe || null); }}
                        className={`rounded-full border-2 border-b-4 px-3 py-1.5 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${active ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-foreground hover:bg-muted"}`}>
                        {presetLabel(p)}
                      </button>
                    );
                  })}
                  <button type="button" data-testid="bg-surprise-me" onClick={surpriseMe}
                    className="flex items-center gap-1.5 rounded-full border-2 border-b-4 border-secondary bg-secondary px-3 py-1.5 font-fredoka text-xs font-bold text-secondary-foreground transition-transform active:translate-y-0.5 active:border-b-2">
                    <Wand2 className="h-3.5 w-3.5" /> Surprise me
                  </button>
                </div>
              </div>
            )}
            <div>
              <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-secondary">Setting</p>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                {SETTINGS.map((s) => (
                  <Tile key={s.key} testid={`bg-setting-${s.key}`} active={setting === s.key}
                    onClick={() => setSetting(setting === s.key ? null : s.key)} label={s.label}
                    img={`/bg-thumbs/${s.key}.jpg`} />
                ))}
              </div>
            </div>
            <div>
              <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-secondary">Vibe</p>
              <div className="grid grid-cols-3 gap-3 sm:grid-cols-4">
                {VIBES.map((v) => (
                  <Tile key={v.key} testid={`bg-vibe-${v.key}`} active={vibe === v.key}
                    onClick={() => setVibe(vibe === v.key ? null : v.key)} label={v.label} img={`/bg-thumbs/vibe-${v.key}.jpg`} />
                ))}
                {activeHoliday && (
                  <button type="button" data-testid="bg-vibe-holiday"
                    onClick={() => setVibe(vibe === "holiday" ? null : "holiday")}
                    className={`relative flex flex-col items-center justify-center gap-1 overflow-hidden rounded-xl border-2 border-b-4 ${vibe === "holiday" ? "border-primary ring-2 ring-primary" : "border-secondary/70 hover:-translate-y-0.5"}`}
                    style={{ background: "linear-gradient(135deg,#e2744f,#f6b45a)" }}>
                    <div className="flex aspect-[4/3] w-full flex-col items-center justify-center text-primary-foreground">
                      <PartyPopper className="h-5 w-5" />
                    </div>
                    <span className="absolute inset-x-0 bottom-0 truncate bg-background/85 px-1.5 py-1 text-center font-fredoka text-[10px] font-semibold text-foreground">{activeHoliday.label}</span>
                  </button>
                )}
              </div>
            </div>
            <Collapsible open={moreOpen} onOpenChange={setMoreOpen}>
              <CollapsibleTrigger asChild>
                <button type="button" data-testid="bg-more-options"
                  aria-expanded={moreOpen}
                  className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-primary">
                  <ChevronDown className={`h-4 w-4 transition-transform ${moreOpen ? "rotate-180" : ""}`} /> More options
                </button>
              </CollapsibleTrigger>
              <CollapsibleContent className="mt-3 space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-secondary">Time of day</p>
                    <div className="flex flex-wrap gap-2">
                      {TOD.map((t) => (
                        <Chip key={t.key} testid={`bg-tod-${t.key}`} active={tod === t.key} onClick={() => setTod(tod === t.key ? null : t.key)}>{t.label}</Chip>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-secondary">Weather</p>
                    <div className="flex flex-wrap gap-2">
                      {WEATHER.map((w) => (
                        <Chip key={w.key} testid={`bg-weather-${w.key}`} active={weather === w.key} onClick={() => setWeather(weather === w.key ? null : w.key)}>{w.label}</Chip>
                      ))}
                    </div>
                  </div>
                </div>
              </CollapsibleContent>
            </Collapsible>
          </TabsContent>

          <TabsContent value="custom" className="mt-4">
            <label htmlFor="bg-custom-prompt" className="mb-2 block font-vt323 text-[13px] uppercase tracking-widest text-secondary">Describe your background</label>
            <textarea id="bg-custom-prompt" data-testid="bg-scene-prompt" value={prompt}
              onChange={(e) => setPrompt(e.target.value.slice(0, MAX_PROMPT))} rows={3} maxLength={MAX_PROMPT}
              placeholder="e.g. a neon-lit diner in the rain, a peach-to-lavender sunset gradient, or a bold tartan pattern"
              className="w-full resize-y rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm text-foreground outline-none focus:border-primary" />
            <p className="mt-1.5 font-nunito text-xs text-muted-foreground">
              Describe any background — a scene, colour, gradient, or pattern not covered by the other tabs.
            </p>
            <p className="mt-1 text-right font-nunito text-[11px] text-muted-foreground">{prompt.length}/{MAX_PROMPT} · checked for safety before generating</p>
          </TabsContent>
        </Tabs>
      </div>

      {/* FINISH */}
      <div className="border-t-2 border-dashed border-border/60 pt-5">
        <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">2 · Finish</p>
        <div className="flex flex-wrap gap-2">
          {FINISHES.map(({ key, label, Icon }) => (
            <button key={key} type="button" data-testid={`bg-finish-${key}`} onClick={() => setFinish(key)}
              className={`flex items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${finish === key ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"}`}>
              <Icon className="h-4 w-4" /> {label}
            </button>
          ))}
        </div>
        {finish === "duotone" && (
          <div className="mt-3 flex flex-wrap gap-3">
            {DUOTONES.map((d) => (
              <button key={d.key} type="button" data-testid={`bg-duotone-${d.key}`} onClick={() => setPalette(d.key)}
                className={`flex flex-col items-center gap-1.5 rounded-xl border-2 p-2 transition-transform hover:scale-105 ${palette === d.key ? "border-primary" : "border-border"}`}>
                <span className="h-8 w-14 rounded-md border border-border" style={{ background: d.css }} />
                <span className="font-fredoka text-[11px] font-semibold text-foreground">{d.label}</span>
              </button>
            ))}
          </div>
        )}
        {finish === "card" && (
          <p className="mt-3 font-nunito text-xs text-muted-foreground">Frames your artwork as an Art Garage trading card with its name and a rarity badge.</p>
        )}
      </div>
    </div>
  );

  const trigger = (
    <button type="button" data-testid="customize-background-trigger" onClick={() => setOpen(true)}
      className="mt-6 flex w-full items-center justify-between gap-3 rounded-2xl border-2 border-b-4 border-border bg-card p-4 text-left transition-transform hover:bg-muted/50 active:translate-y-0.5 active:border-b-2">
      <div className="flex items-center gap-3">
        <span className="h-10 w-10 shrink-0 rounded-xl border-2 border-border" style={triggerStyle} />
        <div>
          <p className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Artwork background</p>
          <p className="font-fredoka text-sm font-bold text-foreground" data-testid="bg-summary">{summary}</p>
        </div>
      </div>
      <span className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-primary"><Pencil className="h-4 w-4" /> Customize</span>
    </button>
  );

  return (
    <div data-testid="background-picker">
      {trigger}
      {isDesktop ? (
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogContent className="flex max-h-[85vh] max-w-2xl flex-col gap-0 overflow-hidden p-0" data-testid="background-overlay">
            <DialogHeader className="px-6 pb-4 pt-6">
              <DialogTitle className="font-fredoka">Artwork background</DialogTitle>
              <DialogDescription className="sr-only">Choose the background and finish for your generated artwork.</DialogDescription>
            </DialogHeader>
            <div className="overflow-y-auto px-6 pb-6">{body}</div>
          </DialogContent>
        </Dialog>
      ) : (
        <Drawer open={open} onOpenChange={setOpen}>
          <DrawerContent className="max-h-[92vh]" data-testid="background-overlay">
            <DrawerHeader><DrawerTitle className="font-fredoka">Artwork background</DrawerTitle>
              <DrawerDescription className="sr-only">Choose the background and finish for your generated artwork.</DrawerDescription>
            </DrawerHeader>
            <div className="overflow-y-auto px-4 pb-8">{body}</div>
          </DrawerContent>
        </Drawer>
      )}
    </div>
  );
}
