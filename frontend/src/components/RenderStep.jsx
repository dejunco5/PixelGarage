import { useState } from "react";
import { ArrowLeft, Check, Loader2, Repeat, Download } from "lucide-react";
import { toast } from "sonner";
import api, { mediaUrl } from "@/lib/api";
import { downloadImage, vehicleFilename } from "@/lib/download";
import { setLastStyle } from "@/lib/bgRecents";
import StylePicker from "@/components/StylePicker";
import BackgroundPicker from "@/components/BackgroundPicker";
import MakeSpriteButton from "@/components/MakeSpriteButton";
import SpriteControls from "@/components/SpriteControls";
import ShareSpriteButton from "@/components/ShareSpriteButton";
import WallpaperSaveButton from "@/components/WallpaperSaveButton";
import SpriteBillingNotice from "@/components/SpriteBillingNotice";
import KeyProblemNotice from "@/components/KeyProblemNotice";
import { BeforeAfterSlider } from "@/components/BeforeAfterSlider";

// Step 2 of the two-step scan flow: choose an art style + background and render
// the artwork (optional), then collect. Reached from the identify result.
export default function RenderStep({
  result, artStyle, setArtStyle, background, setBackground,
  onBack, onCollect, onCollectAndScan, collecting, onSpriteSaved, canUseAi = true,
}) {
  const [saved, setSaved] = useState(false);
  const [styleRef, setStyleRef] = useState(null);
  const [stylePrompt, setStylePrompt] = useState("");
  const [renderMode, setRenderMode] = useState("faithful");
  const [strength, setStrength] = useState(60);
  const [paletteSource, setPaletteSource] = useState("original");
  const spriteSrc = mediaUrl(result.sprite_image);
  const hasSprite = !!result.sprite_image;

  const saveSprite = async () => {
    const ok = await downloadImage(spriteSrc, vehicleFilename(result, "sprite", "png"));
    if (ok) { setSaved(true); setTimeout(() => setSaved(false), 2500); }
    else toast.error("Couldn't save the artwork. Please try again.");
  };

  return (
    <section data-testid="render-step">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-vt323 text-lg uppercase tracking-widest text-secondary">step 2 — render art</p>
          <h2 data-testid="render-title" className="mt-1 font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            {result.make} <span className="text-primary">{result.model}</span>
          </h2>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button
            data-testid="render-back-btn"
            onClick={onBack}
            disabled={collecting}
            className="btn-ghost-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-50"
          >
            <ArrowLeft className="h-4 w-4" /> Back to details
          </button>
          <button
            data-testid="collect-btn"
            onClick={onCollect}
            disabled={collecting}
            className="btn-primary-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-60"
          >
            {collecting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />} Collect
          </button>
          <button
            data-testid="collect-scan-btn"
            onClick={onCollectAndScan}
            disabled={collecting}
            className="btn-ghost-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-50"
          >
            <Repeat className="h-4 w-4" /> Collect &amp; Scan Another
          </button>
        </div>
      </div>

      <p
        data-testid="render-collect-note"
        className="mb-6 rounded-xl border-2 border-dashed border-border bg-muted/40 px-4 py-2.5 text-center font-nunito text-xs text-muted-foreground"
      >
        Rendering art is optional — <span className="font-semibold text-foreground">Collect saves this spot (with or without art) and locks it in</span>.
      </p>

      <div className="mx-auto max-w-3xl">
        {!hasSprite ? (
          result.sprite_status === "needs_billing" ? (
            <SpriteBillingNotice testid="render-sprite-billing" />
          ) : result.sprite_status === "key_problem" ? (
            <KeyProblemNotice message={result.sprite_error} testid="render-key-problem" />
          ) : canUseAi ? (
            <div data-testid="render-controls" className="space-y-6">
              <StylePicker
                value={artStyle}
                onChange={(s) => { setArtStyle(s); if (s !== "custom") setLastStyle(s); }}
                styleRef={styleRef}
                onStyleRefChange={setStyleRef}
                stylePrompt={stylePrompt}
                onStylePromptChange={setStylePrompt}
                renderMode={renderMode}
                onRenderModeChange={setRenderMode}
                strength={strength}
                onStrengthChange={setStrength}
                paletteSource={paletteSource}
                onPaletteSourceChange={setPaletteSource}
              />
              <BackgroundPicker value={background} onChange={setBackground} hasStyleRef={!!styleRef} />
              <MakeSpriteButton
                item={result}
                style={artStyle}
                background={background}
                styleRef={styleRef}
                stylePrompt={stylePrompt}
                renderMode={renderMode}
                strength={strength}
                paletteSource={paletteSource}
                label="Render art"
                busyLabel="Rendering your art…"
                testid="render-art-btn"
                className="btn-primary-cozy flex w-full items-center justify-center gap-2 px-6 py-3.5 text-base disabled:opacity-60"
                onSpriteSaved={onSpriteSaved}
                onNeedsBilling={() => onSpriteSaved?.(result.id, null, "needs_billing")}
              />
            </div>
          ) : null
        ) : (
          <>
            {result.original_image ? (
              <>
                <p className="mb-2 font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">slide to reveal your art</p>
                <BeforeAfterSlider
                  className="mx-auto max-w-md"
                  before={mediaUrl(result.original_image)}
                  after={spriteSrc}
                  beforeLabel="Photo"
                  afterLabel="Art"
                  beforeAlt="source photo"
                  afterAlt="artwork"
                  beforeTestid="render-original"
                  afterTestid="render-sprite"
                />
              </>
            ) : (
              <img src={spriteSrc} alt="art" data-testid="render-sprite" className="mx-auto aspect-square w-full max-w-md rounded-xl bg-muted object-contain" />
            )}

            {canUseAi && result.id && (
              <SpriteControls
                item={result}
                onSpriteSaved={onSpriteSaved}
                onNeedsBilling={() => onSpriteSaved?.(result.id, null, "needs_billing")}
              />
            )}

            <div className="mt-3 flex flex-wrap items-center gap-5">
              <ShareSpriteButton
                recordId={result.id}
                make={result.make}
                model={result.model}
                label="Share artwork"
                testid="share-sprite-btn"
                className="flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70"
              />
              <button
                type="button"
                data-testid="save-sprite-btn"
                onClick={saveSprite}
                className="flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70"
              >
                {saved ? <Check className="h-4 w-4 text-green-600" /> : <Download className="h-4 w-4" />}
                {saved ? "Saved ✓" : "Save artwork"}
              </button>
              <WallpaperSaveButton
                spriteUrl={spriteSrc}
                item={result}
                testid="save-wallpaper-btn"
                className="flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70 disabled:opacity-60"
              />
            </div>
            <p data-testid="sprite-fanart-note" className="mt-3 font-nunito text-xs leading-relaxed text-muted-foreground">
              A personal, transformative art rendering created for your collection — original fan art, not official
              merchandise, and not affiliated with any manufacturer or brand.
            </p>
          </>
        )}
      </div>
    </section>
  );
}
