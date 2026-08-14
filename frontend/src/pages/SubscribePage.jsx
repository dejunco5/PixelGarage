import { useState, useEffect, useCallback } from "react";
import { useNavigate, Link } from "react-router-dom";
import { toast } from "sonner";
import { Crown, Heart, Check, Loader2, Sparkles, ShieldCheck } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { useConfirm } from "@/context/ConfirmContext";
import { previewPrices, openSubscribeCheckout } from "@/lib/paddle";
import { tiers, UNKNOWN_COUNTRY, FREE_SCAN_LIMIT_DISPLAY, PRO_SCAN_LIMIT_DISPLAY, SUPPORTER_SCAN_LIMIT_DISPLAY } from "@/config/tiers";

const TIER_ICON = { Pro: Crown, Supporter: Heart };
const fmtDate = (d) => (d ? new Date(d).toLocaleDateString() : null);

// Format a Paddle amount (minor units string/int) using the currency's own
// decimal rules — no hardcoded divisor, so JPY/USD/etc. are all correct.
const fmtMoney = (minor, currency) => {
  if (minor == null || !currency) return "";
  const digits = new Intl.NumberFormat(undefined, { style: "currency", currency })
    .resolvedOptions().maximumFractionDigits;
  const major = Number(minor) / 10 ** digits;
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(major);
};

export default function SubscribePage() {
  const { user, checkAuth } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const navigate = useNavigate();
  const confirm = useConfirm();
  const isAdmin = !!user?.is_admin;
  const isSupporter = !!user?.is_supporter;
  const isProOnly = !!user?.is_pro && !isSupporter && !isAdmin;
  const topTierMember = isAdmin || isSupporter; // nothing left to buy
  // Admin/Supporter are capped at the same 165/month as any other Supporter
  // unless they're also the Owner or have their own Gemini key — surface that
  // explicitly rather than implying "top tier" means unlimited scanning.
  const scanLimitNote = user?.is_owner
    ? "As the Owner, your scans are unlimited."
    : user?.has_gemini_key
    ? "Your own Gemini key gives you unlimited scans."
    : user?.scan_limit != null
    ? `Your scan limit is ${user.scan_limit}/month.`
    : "";
  const [period, setPeriod] = useState("month");
  const [priceMap, setPriceMap] = useState({}); // priceId -> formatted total string
  const [rawMap, setRawMap] = useState({}); // priceId -> raw total (minor units)
  const [loading, setLoading] = useState(true);
  const [checkingOut, setCheckingOut] = useState(null); // tier name

  const loadPrices = useCallback(async () => {
    setLoading(true);
    try {
      // Server-side country hint from edge headers; null → let Paddle auto-detect.
      let country = null;
      try {
        const { data } = await api.get("/geo/country");
        country = data.country || null;
      } catch { /* non-blocking */ }
      // Never send our internal sentinel to Paddle.
      if (country === UNKNOWN_COUNTRY) country = null;

      const items = [];
      tiers.forEach((t) => ["month", "year"].forEach((p) => items.push({ priceId: t.priceId[p], quantity: 1 })));

      const res = await previewPrices(items, country);
      const map = {};
      const raw = {};
      (res?.data?.details?.lineItems || []).forEach((li) => {
        map[li.price.id] = li.formattedTotals.total; // display Paddle's string as-is
        raw[li.price.id] = Number(li.totals.total); // raw minor units for savings math
      });
      setPriceMap(map);
      setRawMap(raw);
    } catch {
      toast.error("Couldn't load prices. Please refresh and try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadPrices(); }, [loadPrices]);

  // "Months free" saved by paying yearly vs 12× monthly. Averaged across tiers
  // (both work out the same), rounded to a whole month. Null until prices load.
  const savingsMonths = (() => {
    const vals = [];
    tiers.forEach((t) => {
      const m = rawMap[t.priceId.month];
      const y = rawMap[t.priceId.year];
      if (m > 0 && y > 0) vals.push((m * 12 - y) / m);
    });
    if (!vals.length) return null;
    const avg = vals.reduce((a, b) => a + b, 0) / vals.length;
    const rounded = Math.round(avg);
    return rounded >= 1 ? rounded : null;
  })();

  const subscribe = async (tier) => {
    if (!user || user.is_guest) {
      promptSignup("Create a free account first — then you can subscribe.");
      return;
    }
    const priceId = tier.priceId[period];
    setCheckingOut(tier.name);
    try {
      // Existing subscribers change plan IN-PLACE (avoids a duplicate
      // subscription). Preview the prorated charge, confirm, then apply.
      if (user.paddle_subscription_id && user.subscription_status === "active") {
        const { data: pv } = await api.post("/payments/change-plan/preview", { price_id: priceId });
        const amount = fmtMoney(pv.amount_minor, pv.currency);
        const ok = await confirm({
          title: `Switch to ${tier.name}?`,
          description:
            pv.action === "charge" && amount
              ? `You'll be charged ${amount} now — the prorated difference for the rest of your current billing period. Your plan renews at the ${tier.name} price after that.`
              : `Your plan will switch to ${tier.name}. No charge is due right now.`,
          confirmText: amount && pv.action === "charge" ? `Pay ${amount} & switch` : `Switch to ${tier.name}`,
        });
        if (!ok) return;
        await api.post("/payments/change-plan", { price_id: priceId });
        toast.success("Plan updated — applying your new benefits…");
        setTimeout(() => navigate("/welcome"), 900);
        return;
      }
      await openSubscribeCheckout({
        priceId,
        email: user.email,
        customData: { user_id: user.user_id, tier: tier.name.toLowerCase() },
        successUrl: `${window.location.origin}/welcome`,
        onComplete: () => navigate("/welcome"),
      });
    } catch (e) {
      const detail = e?.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Something went wrong. Please try again.");
    } finally {
      setCheckingOut(null);
    }
  };

  // Supporter -> Pro downgrade: scheduled at next renewal, no immediate credit.
  const downgradeToPro = async () => {
    const interval = user?.subscription_interval === "year" ? "year" : "month";
    const proTier = tiers.find((t) => t.name === "Pro");
    const priceId = proTier.priceId[interval];
    const renews = fmtDate(user?.supporter_until);
    const ok = await confirm({
      title: "Switch to Pro?",
      description: `You'll keep all your Supporter perks until${renews ? ` ${renews}` : " your next renewal"}, then move to Pro (ads off). No charge or refund happens now.`,
      confirmText: "Switch to Pro at renewal",
    });
    if (!ok) return;
    setCheckingOut("Pro");
    try {
      await api.post("/payments/change-plan", { price_id: priceId });
      toast.success("Done — you'll switch to Pro at your next renewal.");
      await checkAuth();
    } catch (e) {
      const detail = e?.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't switch plans. Please try again.");
    } finally {
      setCheckingOut(null);
    }
  };

  // Top-tier members (Supporter) and admins have nothing to buy — show status only.
  if (topTierMember) {
    return (
      <div className="mx-auto max-w-lg px-4 py-16" data-testid="subscribe-page">
        <div
          className="flex flex-col items-center gap-4 rounded-2xl border-2 border-primary bg-card p-10 text-center shadow-lg"
          data-testid="member-status-panel"
        >
          <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            {isAdmin ? <ShieldCheck className="h-8 w-8" /> : <Heart className="h-8 w-8 fill-current" />}
          </span>
          {isAdmin ? (
            <>
              <h1 className="font-fredoka text-3xl font-bold text-foreground" data-testid="member-status-title">
                All perks included
              </h1>
              <p className="font-nunito text-base text-muted-foreground">
                As an admin you have every Pro and Supporter perk. There's nothing to subscribe to.
                {" "}{scanLimitNote}
              </p>
            </>
          ) : (
            <>
              <h1 className="font-fredoka text-3xl font-bold text-foreground" data-testid="member-status-title">
                You're a Supporter
              </h1>
              <p className="font-nunito text-base text-muted-foreground" data-testid="member-status-detail">
                Thank you for backing PixelGarage! You have every perk.
                {user?.supporter_until && (
                  <> Your Supporter plan is active until{" "}
                    <span className="font-semibold text-foreground">{fmtDate(user.supporter_until)}</span>.
                  </>
                )}
                {" "}{scanLimitNote}
              </p>
            </>
          )}
          <Link
            to="/home"
            data-testid="member-status-continue"
            className="mt-2 rounded-xl border-2 border-primary bg-primary px-6 py-3 font-fredoka text-sm font-bold text-primary-foreground transition-opacity hover:opacity-90"
          >
            Continue to PixelGarage
          </Link>
          {isSupporter && (
            <button
              data-testid="downgrade-to-pro-btn"
              onClick={downgradeToPro}
              disabled={checkingOut === "Pro"}
              className="mt-1 inline-flex items-center gap-2 font-nunito text-sm font-medium text-muted-foreground underline underline-offset-4 hover:text-foreground disabled:opacity-60"
            >
              {checkingOut === "Pro" && <Loader2 className="h-4 w-4 animate-spin" />}
              Switch to Pro at next renewal
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-10" data-testid="subscribe-page">
      <div className="mb-8 text-center">
        <h1 className="font-fredoka text-4xl font-bold text-foreground sm:text-5xl">Choose your plan</h1>
        <p className="mt-3 font-nunito text-base text-muted-foreground">
          Support PixelGarage and unlock members-only perks. Cancel anytime.
        </p>

        <p className="mx-auto mt-4 max-w-xl font-nunito text-sm text-muted-foreground" data-testid="scan-limit-summary">
          Scans per month — Free: <span className="font-semibold text-foreground">{FREE_SCAN_LIMIT_DISPLAY}</span>{" "}
          · Pro: <span className="font-semibold text-foreground">{PRO_SCAN_LIMIT_DISPLAY}</span>{" "}
          · Supporter: <span className="font-semibold text-foreground">{SUPPORTER_SCAN_LIMIT_DISPLAY}</span>
        </p>

        {isProOnly && (
          <div
            className="mx-auto mt-6 flex max-w-md items-center justify-center gap-2 rounded-xl border-2 border-primary/40 bg-primary/5 px-4 py-3"
            data-testid="pro-active-banner"
          >
            <Crown className="h-4 w-4 shrink-0 text-primary" />
            <p className="font-nunito text-sm text-foreground">
              You're <span className="font-bold">Pro</span>
              {user?.pro_until && (
                <> — active until <span className="font-semibold">{fmtDate(user.pro_until)}</span></>
              )}
              . Upgrade to Supporter below for even more.
            </p>
          </div>
        )}

        {/* Billing period toggle */}
        <div className="mt-6 inline-flex rounded-full border-2 border-border bg-card p-1" data-testid="billing-toggle">
          {[
            { id: "month", label: "Monthly" },
            { id: "year", label: "Yearly" },
          ].map((p) => (
            <button
              key={p.id}
              data-testid={`billing-${p.id}`}
              onClick={() => setPeriod(p.id)}
              className={`inline-flex items-center gap-2 rounded-full px-5 py-1.5 font-fredoka text-sm font-semibold transition-colors ${
                period === p.id ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground"
              }`}
            >
              {p.label}
              {p.id === "year" && savingsMonths ? (
                <span
                  data-testid="yearly-savings-badge"
                  className={`rounded-full px-2 py-0.5 text-xs font-bold ${
                    period === "year"
                      ? "bg-primary-foreground/20 text-primary-foreground"
                      : "bg-primary/15 text-primary"
                  }`}
                >
                  Save {savingsMonths} mo
                </span>
              ) : null}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-20" data-testid="subscribe-loading">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : (
        <div className="grid gap-6 sm:grid-cols-2">
          {tiers.map((tier) => {
            const Icon = TIER_ICON[tier.name] || Sparkles;
            const priceId = tier.priceId[period];
            const priceStr = priceMap[priceId];
            const isCurrent = isProOnly && tier.name === "Pro";
            return (
              <div
                key={tier.name}
                data-testid={`tier-${tier.name.toLowerCase()}`}
                className={`relative flex flex-col rounded-2xl border-2 bg-card p-6 ${
                  tier.highlight ? "border-primary shadow-lg" : "border-border"
                }`}
              >
                {tier.highlight && (
                  <span className="absolute -top-3 left-6 inline-flex items-center gap-1 rounded-full bg-primary px-3 py-0.5 font-fredoka text-xs font-bold text-primary-foreground">
                    <Heart className="h-3 w-3 fill-current" />
                    Most loved
                  </span>
                )}
                <div className="mb-2 flex items-center gap-2">
                  <Icon className="h-5 w-5 text-primary" />
                  <h2 className="font-fredoka text-lg font-bold text-foreground">{tier.name}</h2>
                </div>
                <p className="mb-4 font-nunito text-sm text-muted-foreground">{tier.description}</p>

                <div className="mb-5" data-testid={`tier-price-${tier.name.toLowerCase()}`}>
                  {priceStr ? (
                    <>
                      <span className="font-fredoka text-3xl font-bold text-foreground">{priceStr}</span>
                      <span className="font-nunito text-sm text-muted-foreground"> /{period === "month" ? "month" : "year"}</span>
                    </>
                  ) : (
                    <span className="font-nunito text-sm text-muted-foreground">Price unavailable</span>
                  )}
                </div>

                <ul className="mb-6 flex flex-1 flex-col gap-2">
                  {tier.features.map((f) => (
                    <li key={f} className="flex items-start gap-2 font-nunito text-sm text-foreground">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>

                <button
                  data-testid={`subscribe-btn-${tier.name.toLowerCase()}`}
                  disabled={checkingOut === tier.name || !priceStr || isCurrent}
                  onClick={() => subscribe(tier)}
                  className={`inline-flex items-center justify-center gap-2 rounded-xl border-2 px-5 py-3 font-fredoka text-sm font-bold transition-opacity hover:opacity-90 disabled:opacity-50 ${
                    isCurrent
                      ? "border-border bg-muted text-muted-foreground"
                      : tier.highlight
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-foreground bg-foreground text-background"
                  }`}
                >
                  {checkingOut === tier.name ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                  {isCurrent ? (
                    <>
                      <Check className="h-4 w-4" /> Current plan
                    </>
                  ) : (
                    "Subscribe"
                  )}
                </button>
              </div>
            );
          })}
        </div>
      )}

      <p className="mt-6 text-center font-nunito text-sm text-muted-foreground" data-testid="byok-callout">
        Have your own Gemini API key?{" "}
        <Link to="/settings" className="font-semibold text-primary underline underline-offset-2">
          Add it in Settings
        </Link>{" "}
        for unlimited scans — no subscription required. You can still subscribe to Pro or Supporter for their other perks.
      </p>

      <p className="mt-3 text-center font-nunito text-xs text-muted-foreground" data-testid="subscribe-legal">
        Secure checkout via Paddle, our Merchant of Record. Taxes shown at checkout. Cancel anytime.
      </p>
    </div>
  );
}
