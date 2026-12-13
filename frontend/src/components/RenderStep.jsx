import { useState } from "react";
import { ArrowLeft, Check, Loader2 } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { vehicleFilename } from "@/lib/download";
import { setLastStyle } from "@/lib/bgRecents";
import StylePicker from "@/components/StylePicker";
import BackgroundPicker from "@/components/BackgroundPicker";
import MakeSpriteButton from "@/components/MakeSpriteButton";
import SpriteControls from "@/components/SpriteControls";
import FirstUseTip from "@/components/FirstUseTip";
import { TIPS } from "@/lib/tips";
import ShareSpriteButton from "@/components/ShareSpriteButton";
import ShareImageButton from "@/components/ShareImageButton";
import SpriteBillingNotice from "@/components/SpriteBillingNotice";
import KeyProblemNotice from "@/components/KeyProblemNotice";
import { BeforeAfterSlider } from "@/components/BeforeAfterSlider";

// Step 2 of the two-step scan flow: choose an art style + background and render
// the artwork (optional), then collect. Reached from the identify result.
export default function RenderStep({
  result, artStyle, setArtStyle, background, setBackground,
  onBack, onCollect, collecting, onSpriteSaved, canUseAi = true,
  draft = false, onDraftSave, saving = false,
}) {
  const [rendering, setRendering] = useState(false);
  const [styleRef, setStyleRef] = useState(null);
  const [stylePrompt, setStylePrompt] = useState("");
  const [renderMode, setRenderMode] = useState("faithful");
  const [strength, setStrength] = useState(60);
  const [paletteSource, setPaletteSource] = useState("original");
  const spriteSrc = mediaUrl(result.sprite_image);
  const hasSprite = !!result.sprite_image;

  return (
    <section data-testid="render-step">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-vt323 text-lg uppercase tracking-widest text-secondary">{onCollect ? "step 2 — render artwork" : "render artwork"}</p>
          <h2 data-testid="render-title" className="mt-1 font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            {result.make} <span className="text-primary">{result.model}</span>
          </h2>
        </div>
        {!rendering && (
          <div className="flex flex-wrap items-center gap-3">
            <button
              data-testid="render-back-btn"
              onClick={onBack}
              disabled={collecting}
              className="btn-ghost-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-50"
            >
              <ArrowLeft className="h-4 w-4" /> Back to details
            </button>
          </div>
        )}
      </div>

      {canUseAi && !rendering && <FirstUseTip id="render" {...TIPS.render} className="mx-auto mb-6 max-w-3xl" />}

      {!hasSprite && !rendering && onCollect && (
        <p
          data-testid="render-collect-note"
          className="mb-6 rounded-xl border-2 border-dashed border-border bg-muted/40 px-4 py-2.5 text-center font-nunito text-xs text-muted-foreground"
        >
          Rendering artwork is optional — go back to <span className="font-semibold text-foreground">Collect</span> this spot without artwork and lock it in.
        </p>
      )}

      <div className="mx-auto max-w-3xl">
        {!hasSprite ? (
          result.sprite_status === "needs_billing" ? (
            <SpriteBillingNotice testid="render-sprite-billing" />
          ) : result.sprite_status === "key_problem" ? (
            <KeyProblemNotice message={result.sprite_error} testid="render-key-problem" />
          ) : canUseAi ? (
            <div data-testid="render-controls" className="space-y-6">
              {!rendering && (
                <>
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
                  <BackgroundPicker value={background} onChange={setBackground} hasStyleRef={!!styleRef} styleId={artStyle} />
                </>
              )}
              <MakeSpriteButton
                item={result}
                style={artStyle}
                background={background}
                styleRef={styleRef}
                stylePrompt={stylePrompt}
                renderMode={renderMode}
                strength={strength}
                paletteSource={paletteSource}
                label="Render artwork"
                busyLabel="Rendering your artwork…"
                testid="render-art-btn"
                draft={draft}
                className="btn-primary-cozy flex w-full items-center justify-center gap-2 px-6 py-3.5 text-base disabled:opacity-60"
                onBusyChange={setRendering}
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
                draft={draft}
                onDraftSave={onDraftSave}
                onDraftCancel={onBack}
                saving={saving}
                onSpriteSaved={onSpriteSaved}
                onNeedsBilling={() => onSpriteSaved?.(result.id, null, "needs_billing")}
              />
            )}

            {!draft && <div className="mt-3 flex flex-wrap items-center gap-5">
              <ShareSpriteButton
                recordId={result.id}
                make={result.make}
                model={result.model}
                label="Share artwork"
                testid="share-sprite-btn"
                className="flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70"
              />
              {result.original_image && (
                <ShareImageButton
                  src={mediaUrl(result.original_image)}
                  filename={vehicleFilename(result, "photo", "jpg")}
                  name={`${result.make} ${result.model}`.trim() || "my vehicle"}
                  label="Share photo"
                  testid="share-photo-btn"
                />
              )}
            </div>}
            {onCollect && (
              <button
                data-testid="collect-btn"
                onClick={onCollect}
                disabled={collecting}
                className="btn-secondary-cozy mt-5 flex w-full items-center justify-center gap-2 px-6 py-3.5 text-base disabled:opacity-60"
              >
                {collecting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />} Collect
              </button>
            )}
          </>
        )}
      </div>
    </section>
  );
}
