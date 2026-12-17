import { useState, useEffect, useRef } from "react";
import { HexColorPicker } from "react-colorful";
import { Square, Blend, Sparkles, Camera, PartyPopper, Pencil, Type, Images, Lock, Loader2, PaintBucket, Check } from "lucide-react";
import { getRecentColors, getRecentGradients } from "@/lib/bgRecents";
import api from "@/lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription, DrawerFooter } from "@/components/ui/drawer";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";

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
const BG_MODES = [
  { key: "default", label: "Default", Icon: Square },
  { key: "color", label: "Colour", Icon: PaintBucket },
  { key: "gradient", label: "Gradient", Icon: Blend },
  { key: "scene", label: "Scenes", Icon: Sparkles },
  { key: "custom", label: "Custom", Icon: Type },
  { key: "photo", label: "From Photo", Icon: Camera },
  { key: "ref_scene", label: "From reference", Icon: Images },
];
const MAX_PROMPT = 200;
const MODE_LABEL = Object.fromEntries(BG_MODES.map((m) => [m.key, m.label]));

// Per-style default backdrop swatch + label. MUST mirror services/styles.py _DEFAULT_BG.
// Styles absent here (e.g. custom) use the neutral studio grey.
const STYLE_DEFAULT_BG = {
  pixel_art: { swatch: "#78C3E8", label: "Sky blue" },
  watercolour: { swatch: "#F5F1EA", label: "Cold-press paper" },
  comic_ink: { swatch: "#F7F3E8", label: "Halftone white" },
  oil_painting: { swatch: "#D7D0C4", label: "Canvas taupe" },
  synthwave: { swatch: "#2B0C54", label: "Synth night" },
  pencil_sketch: { swatch: "#F3F1EC", label: "Sketch paper" },
  papercraft: { swatch: "#EFE7D6", label: "Cut-paper cream" },
  low_poly: { swatch: "#DBE3EC", label: "Faceted mist" },
  pop_art: { swatch: "#FFD400", label: "Pop yellow" },
  blueprint: { swatch: "#0D2A6B", label: "Blueprint blue" },
  technical_cutaway: { swatch: "#FFFFFF", label: "Studio white" },
  exploded_view: { swatch: "#0B0B0D", label: "Poster black" },
  xray_view: { swatch: "#0B0B0D", label: "Ghost black" },
  patent_drawing: { swatch: "#EFE6D2", label: "Patent paper" },
  tattoo_flash: { swatch: "#EADBB8", label: "Aged paper" },
  sunday_funnies: { swatch: "#EFE3C2", label: "Newsprint" },
  woodcut_print: { swatch: "#F4F0E6", label: "Off-white paper" },
  claymation: { swatch: "#F3D9DE", label: "Pastel set" },
  brick_build: { swatch: "#D9DBDE", label: "Light grey studio" },
  diecast_toy: { swatch: "#FFFFFF", label: "White studio" },
  vintage_brochure: { swatch: "#F3E6CC", label: "Cream page" },
  travel_poster: { swatch: "#F29E5C", label: "Sunset sky" },
  graffiti: { swatch: "#A4553F", label: "Brick wall" },
  stained_glass: { swatch: "#14161F", label: "Dark backdrop" },
  wood_burn: { swatch: "#D8B98C", label: "Wood" },
  scrimshaw: { swatch: "#EEE6D3", label: "Bone-white" },
  stone_relief: { swatch: "#C9C3B6", label: "Stone" },
  embroidered_patch: { swatch: "#F1E6CF", label: "Cream twill" },
};

// Styles whose own backdrop is part of the look, so the background picker is locked.
const LOCKED_BG_STYLES = {
  blueprint: { label: "Blueprint", note: "its blueprint backdrop fills the whole frame" },
  technical_cutaway: { label: "Technical Cutaway", note: "it always renders on its clean white backdrop" },
  exploded_view: { label: "Exploded View", note: "it always renders on its black backdrop" },
  xray_view: { label: "X-Ray View", note: "it always renders on its black backdrop" },
  patent_drawing: { label: "Patent Drawing", note: "it always renders on aged patent paper" },
  wood_burn: { label: "Wood Burn", note: "it is always burned into a wooden board" },
  scrimshaw: { label: "Scrimshaw", note: "it is always etched on a bone-white surface" },
  stone_relief: { label: "Stone Relief", note: "it is always carved in stone" },
};

// Styles whose background works differently (shown under the background trigger).
const STYLE_BG_NOTES = {
  embroidered_patch: "The patch is always sewn onto denim. Your background becomes the patch's own stitched fill.",
};

// Per-art-style curated scene presets — which settings and vibes to surface for
// each style (keys reference the global SETTINGS/VIBES above). Styles not listed
// (e.g. custom) show the full list.
const STYLE_SCENE = {
  pixel_art: { settings: ["city_night", "racetrack", "mountain_pass", "coastal_road", "forest_road"], vibes: ["neon", "golden_hour", "studio", "snowy", "blue_hour"] },
  watercolour: { settings: ["coastal_road", "forest_road", "countryside", "mountain_pass", "alpine_village"], vibes: ["golden_hour", "autumn", "foggy", "moody", "snowy"] },
  comic_ink: { settings: ["city_night", "racetrack", "industrial", "parking_garage", "gas_station"], vibes: ["neon", "moody", "studio", "rainy", "blue_hour"] },
  oil_painting: { settings: ["countryside", "coastal_road", "mountain_pass", "forest_road", "alpine_village"], vibes: ["golden_hour", "autumn", "moody", "vintage_film", "blue_hour"] },
  synthwave: { settings: ["city_night", "racetrack", "desert_highway", "industrial", "coastal_road"], vibes: ["neon", "cyberpunk_rain", "blue_hour", "moody", "rainy"] },
  pencil_sketch: { settings: ["showroom", "city_night", "industrial", "parking_garage", "mountain_pass"], vibes: ["studio", "moody", "foggy", "vintage_film", "blue_hour"] },
  papercraft: { settings: ["countryside", "coastal_road", "alpine_village", "forest_road", "showroom"], vibes: ["studio", "golden_hour", "snowy", "autumn", "foggy"] },
  low_poly: { settings: ["mountain_pass", "desert_highway", "coastal_road", "racetrack", "showroom"], vibes: ["studio", "golden_hour", "blue_hour", "snowy", "neon"] },
  pop_art: { settings: ["city_night", "racetrack", "gas_station", "showroom", "coastal_road"], vibes: ["neon", "studio", "golden_hour", "vintage_film", "rainy"] },
  technical_cutaway: { settings: ["showroom", "industrial", "parking_garage", "racetrack", "mountain_pass"], vibes: ["studio", "golden_hour", "blue_hour", "foggy", "vintage_film"] },
  exploded_view: { settings: ["showroom", "industrial", "parking_garage", "racetrack", "city_night"], vibes: ["studio", "moody", "neon", "blue_hour", "vintage_film"] },
};

const Chip = ({ active, onClick, children, testid }) => (
  <button
    type="button"
    data-testid={testid}
    onClick={onClick}
    className={`pill-cozy${active ? " is-on" : ""}`}
  >
    {children}
  </button>
);

export default function BackgroundPicker({ value, onChange, hasStyleRef = false, styleId = null }) {
  const [open, setOpen] = useState(false);
  const [isDesktop, setIsDesktop] = useState(
    () => typeof window !== "undefined" && window.matchMedia("(min-width: 768px)").matches
  );

  const [mode, setMode] = useState(value?.mode || "default");
  const [color, setColor] = useState(value?.color || "#5823CD");
  const [gTop, setGTop] = useState(value?.color_top || "#5823CD");
  const [gBottom, setGBottom] = useState(value?.color_bottom || "#0EA5E9");
  const [gStop, setGStop] = useState("top");
  const [setting, setSetting] = useState(value?.setting || null);
  const [vibe, setVibe] = useState(value?.vibe || null);
  const [prompt, setPrompt] = useState(value?.prompt || "");
  const [recentColors] = useState(getRecentColors);
  const [recentGrads] = useState(getRecentGradients);
  const [activeHoliday, setActiveHoliday] = useState(null);
  const [surprising, setSurprising] = useState(false);
  const [surpriseErr, setSurpriseErr] = useState("");

  const locked = LOCKED_BG_STYLES[styleId];
  const disabled = !!locked;
  const styleDefault = STYLE_DEFAULT_BG[styleId] || null;
  const scenePreset = styleId ? STYLE_SCENE[styleId] : null;
  const settingList = SETTINGS.filter((s) => !scenePreset || scenePreset.settings.includes(s.key));
  const vibeList = VIBES.filter((v) => !scenePreset || scenePreset.vibes.includes(v.key));

  useEffect(() => {
    const mq = window.matchMedia("(min-width: 768px)");
    const h = (e) => setIsDesktop(e.matches);
    mq.addEventListener("change", h);
    return () => mq.removeEventListener("change", h);
  }, []);

  useEffect(() => {
    let ok = true;
    api.get("/backgrounds/active-holiday").then((r) => ok && setActiveHoliday(r.data?.holiday || null)).catch(() => {});
    return () => { ok = false; };
  }, []);

  const buildValue = () => {
    if (mode === "color") return { mode: "color", color };
    if (mode === "gradient") return { mode: "gradient", color_top: gTop, color_bottom: gBottom };
    if (mode === "custom") return { mode: "custom", prompt };
    if (mode === "photo") return { mode: "photo" };
    if (mode === "ref_scene") return { mode: "ref_scene" };
    if (mode === "scene") return { mode: "scene", setting, vibe };
    return { mode: "default" };
  };

  // Blueprint fills the frame with its own backdrop, so backgrounds are disabled:
  // force the value to default while it is the selected style.
  useEffect(() => {
    if (disabled && mode !== "default") setMode("default");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [disabled]);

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
  }, [mode, color, gTop, gBottom, setting, vibe, prompt]);

  const surpriseScene = async () => {
    setSurprising(true);
    setSurpriseErr("");
    try {
      const { data } = await api.post("/backgrounds/surprise", { style: styleId });
      if (data?.prompt) {
        setPrompt(data.prompt.slice(0, MAX_PROMPT));
        onChange("custom");
      }
    } catch (e) {
      const code = e?.response?.data?.detail?.code;
      setSurpriseErr(
        code === "own_key_required"
          ? "Add your Gemini key in Settings to use Surprise me."
          : "Couldn't dream up a scene — try again."
      );
    } finally {
      setSurprising(false);
    }
  };

  const handleOpenChange = (o) => {
    // Closing on an empty Custom prompt is meaningless — revert to Default.
    if (!o && mode === "custom" && !prompt.trim()) setMode("default");
    setOpen(o);
  };

  const summary =
    (mode === "default" && styleDefault ? `Default · ${styleDefault.label}` : MODE_LABEL[mode]);
  const triggerStyle =
    mode === "color" ? { background: color }
    : mode === "gradient" ? { background: `linear-gradient(to bottom, ${gTop}, ${gBottom})` }
    : mode === "scene" ? { background: "linear-gradient(135deg, #1f2937, #0ea5e9 120%)" }
    : mode === "custom" ? { background: "linear-gradient(135deg, #e2744f, #5823cd 130%)" }
    : mode === "photo" ? { background: "linear-gradient(135deg, #334155, #f59e0b 130%)" }
    : mode === "ref_scene" ? { background: "linear-gradient(135deg, #0f766e, #e2744f 130%)" }
    : mode === "default" && styleDefault ? { background: styleDefault.swatch }
    : { background: "linear-gradient(180deg, #e9e9ee, #d7d7de)" };

  const body = (
    <div className="space-y-6">
      <div>
        <Tabs value={mode} onValueChange={setMode}>
          <TabsList className="flex h-auto flex-wrap justify-start gap-2 bg-transparent p-0">
            {visibleModes.map(({ key, label, Icon }) => (
              <TabsTrigger
                key={key}
                value={key}
                data-testid={`bg-mode-${key}`}
                className="flex items-center gap-1.5 rounded-xl border-2 border-b-4 border-border bg-card px-3 py-2 font-fredoka text-detail font-semibold text-muted-foreground data-[state=active]:border-primary data-[state=active]:bg-primary data-[state=active]:text-primary-foreground"
              >
                <Icon className="icon-md" /> {label}
              </TabsTrigger>
            ))}
          </TabsList>

          <TabsContent value="default" className="mt-4">
            {styleDefault ? (
              <div className="flex items-center gap-3">
                <span className="h-8 w-8 shrink-0 rounded-lg border-2 border-border" style={{ background: styleDefault.swatch }} />
                <p className="font-nunito text-detail text-muted-foreground">
                  The default <span className="font-semibold text-foreground">{styleDefault.label}</span> background for this art style — a clean, style-matched backdrop.
                </p>
              </div>
            ) : (
              <p className="font-nunito text-detail text-muted-foreground">The classic neutral studio background.</p>
            )}
          </TabsContent>

          <TabsContent value="color" className="mt-4">
            <div className="flex items-start gap-3">
              <div className="pg-colorwheel"><HexColorPicker color={color} onChange={setColor} /></div>
              <div className="flex flex-col items-center gap-1.5">
                <span className="font-data text-fine text-muted-foreground">Preview</span>
                <div data-testid="bg-color-preview" className="h-[180px] w-16 rounded-xl border-2 border-border shadow-inner" style={{ background: color }} />
              </div>
            </div>
            <div className="mt-3 flex flex-col gap-3">
              <label className="flex items-center gap-2 font-fredoka text-detail font-semibold text-muted-foreground">
                HEX
                <input
                  data-testid="bg-color-hex"
                  value={color}
                  onChange={(e) => setColor(e.target.value)}
                  maxLength={7}
                  className="w-28 rounded-lg border-2 border-border bg-card px-2 py-1 font-data text-body text-foreground outline-none focus:border-primary"
                />
              </label>
              {recentColors.length > 0 && (
                <div data-testid="bg-recent-colors">
                  <p className="mb-1.5 font-data text-fine text-muted-foreground">Recent</p>
                  <div className="flex flex-wrap gap-2">
                    {recentColors.map((c) => (
                      <button key={c} type="button" data-testid={`bg-recent-color-${c.replace("#", "")}`}
                        onClick={() => setColor(c)} title={c}
                        className="tap-surface h-7 w-7 rounded-lg border-2 border-border transition-transform hover:scale-110" style={{ background: c }} />
                    ))}
                  </div>
                </div>
              )}
            </div>
          </TabsContent>

          <TabsContent value="gradient" className="mt-4">
            <div className="flex items-start gap-3">
              <div className="pg-colorwheel">
                <HexColorPicker color={gStop === "top" ? gTop : gBottom} onChange={(c) => (gStop === "top" ? setGTop(c) : setGBottom(c))} />
              </div>
              <div className="flex flex-col items-center gap-1.5">
                <span className="font-data text-fine text-muted-foreground">Preview</span>
                <div
                  data-testid="bg-gradient-preview"
                  className="h-[180px] w-16 rounded-xl border-2 border-border shadow-inner"
                  style={{ background: `linear-gradient(to bottom, ${gTop}, ${gBottom})` }}
                />
              </div>
            </div>
            <div className="mt-3 flex flex-col gap-2">
              <div className="flex flex-wrap gap-2">
                <button type="button" data-testid="bg-gradient-top" onClick={() => setGStop("top")}
                  className={`pill-cozy${gStop === "top" ? " is-on" : ""}`}>
                  <span className="h-4 w-4 rounded border border-border" style={{ background: gTop }} /> Top {gTop}
                </button>
                <button type="button" data-testid="bg-gradient-bottom" onClick={() => setGStop("bottom")}
                  className={`pill-cozy${gStop === "bottom" ? " is-on" : ""}`}>
                  <span className="h-4 w-4 rounded border border-border" style={{ background: gBottom }} /> Bottom {gBottom}
                </button>
              </div>
              {recentGrads.length > 0 && (
                <div data-testid="bg-recent-gradients" className="mt-1">
                  <p className="mb-1.5 font-data text-fine text-muted-foreground">Recent</p>
                  <div className="flex flex-wrap gap-2">
                    {recentGrads.map((g, i) => (
                      <button key={`${g.top}-${g.bottom}-${i}`} type="button" data-testid={`bg-recent-gradient-${i}`}
                        onClick={() => { setGTop(g.top); setGBottom(g.bottom); }} title={`${g.top} → ${g.bottom}`}
                        className="tap-surface h-7 w-7 rounded-lg border-2 border-border transition-transform hover:scale-110"
                        style={{ background: `linear-gradient(to bottom, ${g.top}, ${g.bottom})` }} />
                    ))}
                  </div>
                </div>
              )}
            </div>
          </TabsContent>

          <TabsContent value="photo" className="mt-4">
            <p className="font-nunito text-detail text-muted-foreground">
              The AI recreates the environment from your photo to match your chosen artwork style.
            </p>
          </TabsContent>

          <TabsContent value="ref_scene" className="mt-4">
            <p className="font-nunito text-detail text-muted-foreground">
              The AI recreates the <span className="font-semibold text-foreground">setting from your reference image</span> as the background, redrawn in your chosen artwork style. Your vehicle still comes from your own photo. The reference is checked for safety before generating.
            </p>
          </TabsContent>

          <TabsContent value="scene" className="mt-4 space-y-4">
            <div>
              <p className="mb-2 font-data text-body text-muted-foreground">Setting</p>
              <div className="flex flex-wrap gap-2">
                {settingList.map((s) => (
                  <Chip key={s.key} testid={`bg-setting-${s.key}`} active={setting === s.key}
                    onClick={() => setSetting(setting === s.key ? null : s.key)}>{s.label}</Chip>
                ))}
              </div>
            </div>
            <div>
              <p className="mb-2 font-data text-body text-muted-foreground">Vibe</p>
              <div className="flex flex-wrap gap-2">
                {vibeList.map((v) => (
                  <Chip key={v.key} testid={`bg-vibe-${v.key}`} active={vibe === v.key}
                    onClick={() => setVibe(vibe === v.key ? null : v.key)}>{v.label}</Chip>
                ))}
                {activeHoliday && (
                  <button type="button" data-testid="bg-vibe-holiday"
                    onClick={() => setVibe(vibe === "holiday" ? null : "holiday")}
                    className={`pill-cozy${vibe === "holiday" ? " is-on" : ""}`}>
                    <PartyPopper className="icon-sm" /> {activeHoliday.label}
                  </button>
                )}
              </div>
            </div>
            <p data-testid="bg-scene-custom-hint" className="font-nunito text-detail text-muted-foreground">
              Or describe a custom scene using <span className="font-semibold text-foreground">Custom</span>.
            </p>
          </TabsContent>

          <TabsContent value="custom" className="mt-4">
            <div className="mb-2 flex items-center justify-between gap-2">
              <label htmlFor="bg-custom-prompt" className="font-data text-body text-muted-foreground">Describe your background</label>
              <button type="button" data-testid="bg-custom-surprise" onClick={surpriseScene} disabled={surprising}
                className="btn-ghost-cozy btn-sm disabled:opacity-60">
                {surprising ? <Loader2 className="icon-sm animate-spin" /> : <Sparkles className="icon-sm" />} Surprise me
              </button>
            </div>
            <textarea id="bg-custom-prompt" data-testid="bg-scene-prompt" value={prompt}
              onChange={(e) => setPrompt(e.target.value.slice(0, MAX_PROMPT))} rows={3} maxLength={MAX_PROMPT}
              placeholder="e.g. a neon-lit diner in the rain, a peach-to-lavender sunset gradient, or a bold tartan pattern"
              className="w-full resize-y rounded-xl border-2 border-border bg-card p-3 font-nunito text-body text-foreground outline-none focus:border-primary" />
            <p className="mt-1.5 font-nunito text-detail text-muted-foreground">
              Describe any background — a scene, colour, gradient, or pattern not covered by the other tabs. Or tap <span className="font-semibold text-foreground">Surprise me</span> to have the AI craft one grounded in your chosen artwork style.
            </p>
            {surpriseErr && <p data-testid="bg-custom-surprise-err" className="mt-1 font-nunito text-detail text-destructive">{surpriseErr}</p>}
            <p className="mt-1 text-right font-nunito text-fine text-muted-foreground">{prompt.length}/{MAX_PROMPT} · checked for safety before generating</p>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );

  if (disabled) {
    return (
      <div data-testid="background-picker">
        <div
          data-testid="background-disabled-note"
          className="mt-6 flex w-full items-center gap-3 rounded-2xl border-2 border-dashed border-border bg-muted/40 p-4 text-left opacity-80"
        >
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border-2 border-border" style={{ background: styleDefault?.swatch || "#0D2A6B" }}>
            <Lock className={`icon-md ${["technical_cutaway", "patent_drawing"].includes(styleId) ? "text-black/70" : "text-white"}`} />
          </span>
          <div>
            <p className="font-data text-fine text-muted-foreground">Artwork background</p>
            <p className="font-nunito text-detail text-muted-foreground">
              Backgrounds aren't available for the <span className="font-semibold text-foreground">{locked?.label}</span> style — {locked?.note}.
            </p>
          </div>
        </div>
      </div>
    );
  }

  // Choices apply as you pick; Done just confirms and closes (swipe / Esc / outside tap still work).
  const done = (
    <button type="button" data-testid="background-done-btn" onClick={() => handleOpenChange(false)} className="btn-primary-cozy btn-md w-full sm:w-auto">
      <Check className="icon-md" /> Done
    </button>
  );

  const trigger = (
    <button type="button" data-testid="customize-background-trigger" onClick={() => setOpen(true)}
      className="tap-surface mt-6 flex w-full items-center justify-between gap-3 rounded-2xl border-2 border-b-4 border-border bg-card p-4 text-left transition-transform hover:bg-muted/50 active:translate-y-0.5 active:border-b-2">
      <div className="flex items-center gap-3">
        <span className="h-10 w-10 shrink-0 rounded-xl border-2 border-border" style={triggerStyle} />
        <div>
          <p className="font-data text-fine text-muted-foreground">Artwork background</p>
          <p className="font-fredoka text-body font-bold text-foreground" data-testid="bg-summary">{summary}</p>
        </div>
      </div>
      <span className="flex items-center gap-1.5 font-fredoka text-detail font-semibold text-primary"><Pencil className="icon-md" /> Customise</span>
    </button>
  );

  return (
    <div data-testid="background-picker">
      {trigger}
      {STYLE_BG_NOTES[styleId] && (
        <p data-testid="background-style-note" className="mt-2 px-1 font-nunito text-detail text-muted-foreground">
          {STYLE_BG_NOTES[styleId]}
        </p>
      )}
      {isDesktop ? (
        <Dialog open={open} onOpenChange={handleOpenChange}>
          <DialogContent className="flex max-h-[85vh] max-w-2xl flex-col gap-0 overflow-hidden p-0" data-testid="background-overlay">
            <DialogHeader className="px-6 pb-4 pt-6">
              <DialogTitle className="font-fredoka">Artwork Background</DialogTitle>
              <DialogDescription className="sr-only">Choose the background for your generated artwork.</DialogDescription>
            </DialogHeader>
            <div className="overflow-y-auto px-6 pb-6">{body}</div>
            <div className="flex justify-end border-t-2 border-border px-6 py-4">{done}</div>
          </DialogContent>
        </Dialog>
      ) : (
        <Drawer open={open} onOpenChange={handleOpenChange}>
          <DrawerContent className="max-h-[92vh]" data-testid="background-overlay">
            <DrawerHeader><DrawerTitle className="font-fredoka">Artwork background</DrawerTitle>
              <DrawerDescription className="sr-only">Choose the background for your generated artwork.</DrawerDescription>
            </DrawerHeader>
            <div className="overflow-y-auto px-4 pb-4">{body}</div>
            <DrawerFooter className="px-4">{done}</DrawerFooter>
          </DrawerContent>
        </Drawer>
      )}
    </div>
  );
}
