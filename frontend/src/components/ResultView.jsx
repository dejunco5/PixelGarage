import { useState, useEffect } from "react";
import { VehicleTitle } from "@/components/InfoBlocks";
import { RotateCcw, Car, Check, Loader2, Key, PenLine, Tag, Pencil, Trash2, Wand2 } from "lucide-react";
import ShareSpriteButton from "@/components/ShareSpriteButton";
import RarityBadge from "@/components/RarityBadge";
import { mediaUrl } from "@/lib/api";
import { vehicleFilename } from "@/lib/download";
import { tierFromScore, rarityMeta } from "@/lib/rarity";
import { kindLabel, KINDS } from "@/lib/kind";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";
import KindPills from "@/components/KindPills";
import VisibilityPicker, { VEHICLE_VISIBILITY_HINTS } from "@/components/VisibilityPicker";
import ShareImageButton from "@/components/ShareImageButton";
import { celebrate } from "@/lib/badges";
import { toast } from "sonner";

import { formatColorLivery, formatTrim } from "@/lib/mapUtils";
import { VehicleTraitSelector } from "@/components/VehicleTraits";
import SignUpNudge from "@/components/SignUpNudge";
import SpriteBillingNotice from "@/components/SpriteBillingNotice";
import KeyProblemNotice from "@/components/KeyProblemNotice";
import SpriteControls from "@/components/SpriteControls";
import ScannedTag from "@/components/ScannedTag";
import { BeforeAfterSlider } from "@/components/BeforeAfterSlider";
import { FieldError } from "@/components/FieldError";
import FirstUseTip from "@/components/FirstUseTip";
import { TIPS } from "@/lib/tips";

const Stat = ({ label, value }) => (
  <div className="card-cozy p-3">
    <p className="font-vt323 text-[14px] uppercase tracking-wider text-primary">
      {label}
    </p>
    <p className="mt-1 font-fredoka text-sm font-semibold text-foreground">
      {value || "—"}
    </p>
  </div>
);

// Scans already celebrated this session, so returning to the details step doesn't re-fire.
const celebratedScans = new Set();
const CELEBRATED_TIERS = { epic: "an", legendary: "a", mythic: "a" };


export default function ResultView({
  result,
  collecting,
  savingDetails = false,
  owned,
  setOwned,
  visibility,
  setVisibility,
  onScanAgain,
  onAbandon,
  onCollect,
  onGoRender,
  notes = "",
  setNotes,
  traits = [],
  setTraits,
  demo = false,
  onSignup,
  onSpriteSaved,
  onEditDetails,
  canUseAi = true,
  fieldErrors = {},
}) {
  const vt = (result.vehicle_type || "").toLowerCase();
  const unknown = !vt || ["none", "unknown", "n/a"].includes(vt);
  const trim = formatTrim(result);
  const [rarity, setRarity] = useState(null);
  const [editing, setEditing] = useState(false);
  const canEdit = !unknown && !demo && typeof onEditDetails === "function";


  useEffect(() => {
    if (unknown || !result.make || result.rarity_score == null) {
      setRarity(null);
      return;
    }
    const r = {
      tier: tierFromScore(result.rarity_score),
      score: result.rarity_score,
      reason: result.rarity_reason || null,
      kind: result.is_toy ? "toy" : result.is_fictional ? "fictional" : "",
    };
    setRarity(r);
    const key = result.id || `${result.make}|${result.model}|${result.rarity_score}`;
    if (CELEBRATED_TIERS[r.tier] && !celebratedScans.has(key)) {
      celebratedScans.add(key);
      const meta = rarityMeta(r.tier);
      celebrate(meta.confetti);
      toast.success(
        `${meta.label} find!`,
        {
          description: `Your ${result.make} ${result.model} is ${CELEBRATED_TIERS[r.tier]} ${meta.label} ${r.kind === "toy" ? "toy" : "real-world"} rarity.`,
          duration: 5000,
        }
      );
    }
  }, [unknown, result.id, result.make, result.model, result.rarity_score, result.rarity_reason, result.is_toy, result.is_fictional]);
  const spriteSrc = mediaUrl(result.sprite_image);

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
                  : "Art Garage only collects things you can ride with moving parts — cars, bikes, boats, planes, and the like. Try scanning a real ride!"}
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
                <VehicleTitle make={result.make} model={result.model} />
              </h2>
              {!demo && <ScannedTag item={result} className="mt-2" testid="result-scanned-tag" />}
            </>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-3">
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
                {onGoRender && (
                  <button
                    data-testid="go-render-btn"
                    onClick={onGoRender}
                    disabled={collecting || savingDetails}
                    className="btn-primary-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-60"
                  >
                    <Wand2 className="h-4 w-4" /> Render artwork →
                  </button>
                )}
                <button
                  data-testid="collect-btn"
                  onClick={onCollect}
                  disabled={collecting || savingDetails}
                  className="btn-secondary-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-60"
                >
                  {collecting ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Check className="h-4 w-4" />
                  )}
                  Collect
                </button>
              </>
            )
          )}
          <button
            data-testid="scan-again-btn"
            onClick={onScanAgain}
            disabled={collecting || savingDetails}
            className="btn-ghost-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-50"
          >
            <RotateCcw className="h-4 w-4" /> Scan Again
          </button>
          {onAbandon && !demo && (
            <button
              data-testid="abandon-btn"
              onClick={onAbandon}
              disabled={collecting || savingDetails}
              title="Discard this scan and all your choices, and start over"
              className="btn-danger-cozy flex items-center gap-2 px-5 py-3 disabled:opacity-50"
            >
              <Trash2 className="h-4 w-4" /> Abandon
            </button>
          )}
        </div>
      </div>

      {!unknown && !demo && (
        <p
          data-testid="collect-lock-note"
          className="mb-6 rounded-xl border-2 border-dashed border-border bg-muted/40 px-4 py-2.5 text-center font-nunito text-xs text-muted-foreground"
        >
          Fine tune the details below
        </p>
      )}
      {!unknown && !demo && (
        <FirstUseTip
          id="scan_result"
          title={TIPS.scan_result.title}
          points={[
            TIPS.scan_result.points[0],
            onGoRender ? TIPS.scan_result.points[1] : "Tap Collect to save it to your garage.",
            ...(rarity ? [TIPS.scan_result.points[2]] : []),
          ]}
          className="mx-auto mb-6 max-w-3xl"
        />
      )}

      <div className="mx-auto max-w-3xl">
        {result.sprite_image && result.original_image && !unknown ? (
          <>
            <p className="mb-2 font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">
              slide to reveal your artwork
            </p>
            <BeforeAfterSlider
              className="mx-auto max-w-md"
              before={mediaUrl(result.original_image)}
              after={spriteSrc}
              beforeLabel="Photo"
              afterLabel="Artwork"
              beforeAlt="source photo"
              afterAlt="artwork"
              beforeTestid="result-original"
              afterTestid="result-sprite"
            />
          </>
        ) : (
          <div>
            <p className="mb-2 font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">
              {result.sprite_image ? "rendered artwork" : "source photo"}
            </p>
            <div className="card-cozy relative mx-auto max-w-md overflow-hidden p-0">
              {result.sprite_image ? (
                <img
                  src={spriteSrc}
                  alt="artwork"
                  data-testid="result-sprite"
                  className="aspect-square w-full bg-muted object-contain"
                />
              ) : result.original_image ? (
                <img
                  src={mediaUrl(result.original_image)}
                  alt="original"
                  data-testid="result-original"
                  className="max-h-[420px] w-full bg-muted object-contain"
                />
              ) : null}
              {!result.sprite_image && !result.original_image && (
                <div className="flex min-h-[300px] flex-col items-center justify-center gap-3 p-8 text-center">
                  <Car className="h-10 w-10 text-muted-foreground" />
                  <p className="font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">
                    {unknown ? "Not a rideable vehicle — no artwork" : "Artwork unavailable"}
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {!result.sprite_image && result.sprite_status === "needs_billing" && !demo && (
          <div className="mx-auto max-w-md"><SpriteBillingNotice testid="result-sprite-billing" /></div>
        )}
        {!result.sprite_image && result.sprite_status === "key_problem" && !demo && (
          <div className="mx-auto max-w-md"><KeyProblemNotice message={result.sprite_error} testid="result-key-problem" /></div>
        )}

        {result.sprite_image && !demo && !unknown && canUseAi && result.id && (
          <SpriteControls
            item={result}
            onSpriteSaved={onSpriteSaved}
            onNeedsBilling={() => onSpriteSaved?.(result.id, null, "needs_billing")}
          />
        )}

        {result.sprite_image && !demo && result.id && (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <ShareSpriteButton
              recordId={result.id}
              make={result.make}
              model={result.model}
              label="Share artwork"
              testid="share-sprite-btn"
            />
            {result.original_image && (
              <ShareImageButton
                src={mediaUrl(result.original_image)}
                filename={vehicleFilename(result, "photo", "jpg")}
                label="Share photo"
                testid="share-photo-btn"
              />
            )}
          </div>
        )}
        {result.sprite_image && !unknown && (
          <p
            data-testid="sprite-fanart-note"
            className="mt-3 font-nunito text-xs leading-relaxed text-muted-foreground"
          >
            A personal, transformative artwork created for your collection — original
            fan art, not official merchandise, and not affiliated with any manufacturer or brand.
          </p>
        )}
      </div>

      {demo && !unknown && (
        <SignUpNudge
          testid="scan-result-nudge"
          className="mt-6"
          message="Love it? Create a free account to save this artwork to your Garage, share it, and start earning badges."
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

      {!unknown && !demo && setVisibility && (
        <div className="mt-4">
          <p className="mb-2 font-fredoka text-sm font-semibold text-foreground">Who can see this vehicle</p>
          <VisibilityPicker value={visibility} onChange={setVisibility} hints={VEHICLE_VISIBILITY_HINTS} testid="result-visibility" />
        </div>
      )}

      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Type" value={[result.vehicle_type, kindLabel(result)].filter(Boolean).join(" · ")} />
        <Stat label="Make" value={result.make} />
        <Stat label="Model" value={result.model} />
        {trim && <Stat label="Trim" value={trim} />}
        <Stat label="Year" value={result.year} />
        <Stat label="Colour" value={formatColorLivery(result) || result.color} />
        <Stat label="Body Style" value={result.body_type} />
        <Stat label="Confidence" value={result.confidence} />
      </div>

      {canEdit && (
        <div className="mt-6">
          <button
            type="button"
            data-testid="edit-details-btn"
            onClick={() => setEditing((v) => !v)}
            className="flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70"
          >
            <Pencil className="h-4 w-4" /> {editing ? "Done editing" : "Edit details"}
          </button>
          {editing && (
            <div data-testid="edit-details-form" className="card-cozy mt-3 grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
              <label className="flex flex-col gap-1">
                <span className="font-vt323 text-[13px] uppercase tracking-wider text-primary">Type</span>
                <select
                  data-testid="edit-type"
                  value={result.vehicle_type || "Car"}
                  onChange={(e) => onEditDetails({ vehicle_type: e.target.value })}
                  className="rounded-xl border-2 border-border bg-card p-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary"
                >
                  {VEHICLE_TYPES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
                </select>
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-vt323 text-[13px] uppercase tracking-wider text-primary">Make</span>
                <input
                  data-testid="edit-make"
                  value={result.make || ""}
                  onChange={(e) => onEditDetails({ make: e.target.value })}
                  maxLength={60}
                  className="rounded-xl border-2 border-border bg-card p-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-vt323 text-[13px] uppercase tracking-wider text-primary">Model</span>
                <input
                  data-testid="edit-model"
                  value={result.model || ""}
                  onChange={(e) => onEditDetails({ model: e.target.value })}
                  maxLength={80}
                  className="rounded-xl border-2 border-border bg-card p-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-vt323 text-[13px] uppercase tracking-wider text-primary">Year</span>
                <input
                  data-testid="edit-year"
                  value={result.year || ""}
                  onChange={(e) => onEditDetails({ year: e.target.value })}
                  maxLength={12}
                  placeholder="e.g. 1998"
                  className="rounded-xl border-2 border-border bg-card p-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-vt323 text-[13px] uppercase tracking-wider text-primary">Colour</span>
                <input
                  data-testid="edit-color"
                  value={result.color || ""}
                  onChange={(e) => onEditDetails({ color: e.target.value })}
                  maxLength={40}
                  placeholder="e.g. Red"
                  className="rounded-xl border-2 border-border bg-card p-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-vt323 text-[13px] uppercase tracking-wider text-primary">Trim</span>
                <input
                  data-testid="edit-trim"
                  value={result.trim || ""}
                  onChange={(e) => onEditDetails({ trim: e.target.value })}
                  maxLength={60}
                  placeholder="e.g. Turbo"
                  className="rounded-xl border-2 border-border bg-card p-2.5 font-nunito text-sm text-foreground outline-none focus:border-primary"
                />
              </label>
              <div className="flex flex-wrap items-center gap-2 sm:col-span-3">
                {KINDS.filter((k) => k.id !== "real").map(({ id, Icon }) => {
                  const on = !!result[`is_${id}`];
                  return (
                    <button
                      key={id}
                      type="button"
                      data-testid={`edit-${id}-toggle`}
                      aria-pressed={on}
                      onClick={() => onEditDetails({ [`is_${id}`]: !on, rarity_score: null, rarity_reason: null })}
                      className={`btn-toggle-cozy gap-2 px-4 py-2 text-sm${on ? " is-on" : ""}`}
                    >
                      <Icon className="h-4 w-4" /> {id === "toy" ? "It's a toy" : "It's fictional"}
                    </button>
                  );
                })}
                <span className="font-nunito text-xs text-muted-foreground">Changing these re-rates the rarity with AI when you continue.</span>
              </div>
            </div>
          )}
          <FieldError testid="result-details-error" message={fieldErrors.details} className="mt-2" appeal={{ field: "details", text: [result?.make, result?.model, result?.color, result?.trim].filter(Boolean).join(" / "), context: "Vehicle details" }} />
        </div>
      )}

      {!unknown && result.vehicle_blurb && (
        <p
          data-testid="result-vehicle-blurb"
          className="mt-6 border-l-4 border-primary/60 pl-4 font-nunito text-base italic leading-relaxed text-foreground"
        >
          {result.vehicle_blurb}
        </p>
      )}

      {(rarity || result.is_toy || result.is_fictional) && !unknown && (
        <div className="mt-6 flex flex-wrap items-center gap-2" data-testid="result-rarity">
          <KindPills item={result} testid="result-kind" />
          {rarity && <RarityBadge rarity={rarity} size="md" testid="result-rarity-badge" />}
        </div>
      )}

      {!unknown && !demo && (
        <div className="mt-6">
          <div className="mb-2 flex items-center gap-2">
            <Tag className="h-4 w-4 text-secondary" />
            <span className="font-fredoka text-sm font-semibold text-foreground">
              Traits <span className="font-nunito font-normal text-muted-foreground">— add some character (optional)</span>
            </span>
          </div>
          <VehicleTraitSelector value={traits} onChange={setTraits} vehicleType={result.vehicle_type} toy={!!result.is_toy} />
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
          <FieldError testid="scan-notes-error" message={fieldErrors.notes} appeal={{ field: "notes", text: notes, context: "Spot notes" }} />
        </div>
      )}

    </section>
  );
}
