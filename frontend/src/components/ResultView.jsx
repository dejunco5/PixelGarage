import { useState, useEffect } from "react";
import { RotateCcw, Car, Check, Repeat, Loader2, Key, Share2, PenLine, Tag, Wand2 } from "lucide-react";
import { shareSprite } from "@/lib/share";
import ShareSpriteButton from "@/components/ShareSpriteButton";
import RarityBadge from "@/components/RarityBadge";
import api, { formatApiError } from "@/lib/api";
import { celebrate } from "@/lib/badges";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog";
import BackgroundPicker from "@/components/BackgroundPicker";
import { pushRecentBackground } from "@/lib/bgRecents";

import { formatColorLivery, formatTrim } from "@/lib/mapUtils";
import { VehicleTraitSelector } from "@/components/VehicleTraits";
import SignUpNudge from "@/components/SignUpNudge";
import { BeforeAfterSlider } from "@/components/BeforeAfterSlider";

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

export default function ResultView({
  result,
  collecting,
  owned,
  setOwned,
  onScanAgain,
  onCollect,
  onCollectAndScan,
  notes = "",
  setNotes,
  traits = [],
  setTraits,
  demo = false,
  onSignup,
}) {
  const vt = (result.vehicle_type || "").toLowerCase();
  const unknown = !vt || ["none", "unknown", "n/a"].includes(vt);
  const trim = formatTrim(result);
  const [rarity, setRarity] = useState(null);
  const [spriteOverride, setSpriteOverride] = useState(null);
  const [showBg, setShowBg] = useState(false);
  const [bg, setBg] = useState({ mode: "default" });
  const [reforging, setReforging] = useState(false);

  useEffect(() => {
    setSpriteOverride(null);
  }, [result.id]);

  const applyBackground = async () => {
    setReforging(true);
    try {
      const { data } = await api.post(`/garage/${result.id}/regenerate-sprite`, { background: bg });
      setSpriteOverride(data.sprite_image);
      result.sprite_image = data.sprite_image;
      result.bg_mode = data.bg_mode;
      if (bg.mode === "color" || bg.mode === "gradient") pushRecentBackground(bg);
      setShowBg(false);
      toast.success("Fresh background applied! ✨");
    } catch (e) {
      toast.error(formatApiError(e, "Couldn't apply that background. Try another."));
    } finally {
      setReforging(false);
    }
  };

  useEffect(() => {
    if (unknown || !result.make) {
      setRarity(null);
      return;
    }
    let cancelled = false;
    api
      .get("/community/rarity-lookup", {
        params: {
          make: result.make,
          model: result.model || "",
          vehicle_type: result.vehicle_type || "",
          livery: result.livery || "",
        },
      })
      .then(({ data }) => {
        if (cancelled) return;
        const r = data.rarity || null;
        setRarity(r);
        if (r && (r.tier === "epic" || r.tier === "legendary")) {
          celebrate();
          toast.success(
            r.tier === "legendary" ? "Legendary find! 👑" : "Epic find! ✨",
            {
              description: `Your ${result.make} ${result.model} is ${
                r.tier === "legendary" ? "a Legendary" : "an Epic"
              } rarity in the community.`,
              duration: 5000,
            }
          );
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [unknown, result.make, result.model, result.vehicle_type, result.livery]);
  const spriteSrc = spriteOverride || result.sprite_image;

  return (
    <section data-testid="result-view">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          {unknown ? (
            <>
              <p className="font-vt323 text-lg uppercase tracking-widest text-secondary">
                not a rideable vehicle
              </p>
              <h2
                data-testid="result-title"
                className="mt-1 font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl"
              >
                Hmm, can't add <span className="text-primary">that one</span>
              </h2>
              <p className="mt-2 max-w-md font-nunito text-sm text-muted-foreground">
                {result.hint
                  ? result.hint
                  : "PixelGarage only collects things you can ride with moving parts — cars, bikes, boats, planes, and the like. Try scanning a real ride!"}
              </p>
            </>
          ) : (
            <>
              <p className="font-vt323 text-lg uppercase tracking-widest text-secondary">
                identification complete
              </p>
              <h2
                data-testid="result-title"
                className="mt-1 font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl"
              >
                {result.make} <span className="text-primary">{result.model}</span>
              </h2>
              {rarity && (
                <div className="mt-3" data-testid="result-rarity">
                  <RarityBadge rarity={rarity} showBlurb size="md" testid="result-rarity-badge" />
                </div>
              )}
            </>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button
            data-testid="scan-again-btn"
            onClick={onScanAgain}
            disabled={collecting}
            className="btn-ghost-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-50"
          >
            <RotateCcw className="h-4 w-4" /> Scan Again
          </button>
          {!unknown && (
            demo ? (
              <button
                data-testid="demo-save-signup"
                onClick={onSignup}
                className="btn-primary-cozy flex items-center gap-2 px-5 py-3"
              >
                <Check className="h-4 w-4" /> Sign up to save this
              </button>
            ) : (
              <>
                <button
                  data-testid="collect-btn"
                  onClick={onCollect}
                  disabled={collecting}
                  className="btn-primary-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-60"
                >
                  {collecting ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Check className="h-4 w-4" />
                  )}
                  Collect
                </button>
                <button
                  data-testid="collect-scan-btn"
                  onClick={onCollectAndScan}
                  disabled={collecting}
                  className="btn-ghost-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-50"
                >
                  <Repeat className="h-4 w-4" /> Collect &amp; Scan Another
                </button>
              </>
            )
          )}
        </div>
      </div>

      <div className="mx-auto max-w-3xl">
        {result.sprite_image && result.original_image && !unknown ? (
          <>
            <p className="mb-2 font-vt323 text-base uppercase tracking-widest text-muted-foreground">
              slide to reveal your sprite
            </p>
            <BeforeAfterSlider
              before={result.original_image}
              after={spriteSrc}
              beforeLabel="Photo"
              afterLabel="Sprite"
              beforeAlt="source photo"
              afterAlt="pixel sprite"
              beforeTestid="result-original"
              afterTestid="result-sprite"
            />
          </>
        ) : (
          <div>
            <p className="mb-2 font-vt323 text-base uppercase tracking-widest text-muted-foreground">
              {result.sprite_image ? "forged pixel sprite" : "source photo"}
            </p>
            <div className="card-cozy overflow-hidden p-0">
              {result.sprite_image ? (
                <img
                  src={spriteSrc}
                  alt="sprite"
                  data-testid="result-sprite"
                  className="max-h-[420px] w-full bg-muted object-contain"
                />
              ) : result.original_image ? (
                <img
                  src={result.original_image}
                  alt="original"
                  data-testid="result-original"
                  className="max-h-[420px] w-full bg-muted object-contain"
                />
              ) : (
                <div className="flex min-h-[300px] flex-col items-center justify-center gap-3 p-8 text-center">
                  <Car className="h-10 w-10 text-muted-foreground" />
                  <p className="font-vt323 text-base uppercase tracking-widest text-muted-foreground">
                    {unknown ? "Not a rideable vehicle — no sprite" : "Sprite unavailable"}
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {result.sprite_image && !demo && result.id && (
          <div className="mt-3 flex flex-wrap items-center gap-5">
            <ShareSpriteButton
              recordId={result.id}
              make={result.make}
              model={result.model}
              label="Share Sprite"
              testid="share-sprite-btn"
              className="flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70"
            />
            {!unknown && (
              <button
                type="button"
                data-testid="reroll-bg-btn"
                onClick={() => setShowBg(true)}
                className="flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70"
              >
                <Wand2 className="h-4 w-4" /> Try another background
              </button>
            )}
          </div>
        )}
        {result.sprite_image && !unknown && (
          <p
            data-testid="sprite-fanart-note"
            className="mt-3 font-nunito text-xs leading-relaxed text-muted-foreground"
          >
            A personal, transformative pixel-art rendering created for your collection — original
            fan art, not official merchandise, and not affiliated with any manufacturer or brand.
          </p>
        )}
      </div>

      {demo && !unknown && (
        <SignUpNudge
          testid="scan-result-nudge"
          className="mt-6"
          message="Love it? Create a free account to save this sprite to your Garage, share it, and start earning badges."
          cta="Sign up to save & share"
        />
      )}

      {!unknown && !demo && (
        <button
          type="button"
          data-testid="own-toggle"
          onClick={() => setOwned(!owned)}
          className={`mt-6 flex w-full items-center gap-3 rounded-xl border-2 px-4 py-3 text-left transition-colors duration-150 ${
            owned
              ? "border-primary bg-primary/10"
              : "border-border bg-card hover:bg-muted"
          }`}
        >
          <span
            className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-md border-2 ${
              owned ? "border-primary bg-primary text-primary-foreground" : "border-border bg-background"
            }`}
          >
            {owned && <Check className="h-4 w-4" />}
          </span>
          <span className="font-fredoka text-sm font-semibold text-foreground">
            <Key className="mr-1.5 inline h-4 w-4 align-[-2px] text-primary" />
            I own this vehicle
            <span className="font-nunito font-normal text-muted-foreground">
              {" "}— show it on your public profile
            </span>
          </span>
        </button>
      )}

      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Type" value={result.vehicle_type} />
        <Stat label="Make" value={result.make} />
        <Stat label="Model" value={result.model} />
        {trim && <Stat label="Trim" value={trim} />}
        <Stat label="Year" value={result.year} />
        <Stat label="Color" value={formatColorLivery(result) || result.color} />
        <Stat label="Body Style" value={result.body_type} />
        <Stat label="Confidence" value={result.confidence} />
      </div>

      {!unknown && result.vehicle_blurb && (
        <p
          data-testid="result-vehicle-blurb"
          className="mt-6 border-l-4 border-primary/60 pl-4 font-nunito text-base italic leading-relaxed text-foreground"
        >
          {result.vehicle_blurb}
        </p>
      )}

      {!unknown && !demo && (
        <div className="mt-6">
          <div className="mb-2 flex items-center gap-2">
            <Tag className="h-4 w-4 text-secondary" />
            <span className="font-fredoka text-sm font-semibold text-foreground">
              Traits <span className="font-nunito font-normal text-muted-foreground">— add some character (optional)</span>
            </span>
          </div>
          <VehicleTraitSelector value={traits} onChange={setTraits} vehicleType={result.vehicle_type} />
        </div>
      )}

      {!unknown && !demo && (
        <div className="mt-6">
          <label
            htmlFor="scan-notes"
            className="mb-2 flex items-center gap-2 font-fredoka text-sm font-semibold text-foreground"
          >
            <PenLine className="h-4 w-4 text-primary" /> Notes (optional)
          </label>
          <textarea
            id="scan-notes"
            data-testid="scan-notes-input"
            value={notes}
            onChange={(e) => setNotes?.(e.target.value)}
            maxLength={1000}
            rows={3}
            placeholder="Where you spotted it, a memory, mods, why it caught your eye…"
            className="w-full resize-y rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm leading-relaxed text-foreground outline-none transition-colors focus:border-primary"
          />
        </div>
      )}

      <Dialog open={showBg} onOpenChange={(o) => !reforging && setShowBg(o)}>
        <DialogContent
          data-testid="reroll-bg-dialog"
          className="max-h-[88vh] overflow-y-auto sm:max-w-lg"
        >
          <DialogHeader>
            <DialogTitle className="font-fredoka">Try another background</DialogTitle>
          </DialogHeader>
          <p className="font-nunito text-sm text-muted-foreground">
            Re-roll just the background — your vehicle sprite is re-forged from the same photo, no
            re-scan needed.
          </p>
          <BackgroundPicker value={bg} onChange={setBg} />
          <DialogFooter>
            <button
              type="button"
              data-testid="reroll-cancel-btn"
              onClick={() => setShowBg(false)}
              disabled={reforging}
              className="btn-ghost-cozy px-5 py-2.5 disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="button"
              data-testid="reroll-apply-btn"
              onClick={applyBackground}
              disabled={reforging}
              className="btn-primary-cozy flex items-center justify-center gap-2 px-5 py-2.5 disabled:opacity-60"
            >
              {reforging ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Forging…
                </>
              ) : (
                <>
                  <Wand2 className="h-4 w-4" /> Apply background
                </>
              )}
            </button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </section>
  );
}
