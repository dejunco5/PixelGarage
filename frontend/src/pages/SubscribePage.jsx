import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Crown, Heart, Check, Loader2, Sparkles } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { previewPrices, openSubscribeCheckout } from "@/lib/paddle";
import { tiers, UNKNOWN_COUNTRY } from "@/config/tiers";

const TIER_ICON = { Pro: Crown, Supporter: Heart };

export default function SubscribePage() {
  const { user } = useAuth();
  const navigate = useNavigate();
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
    } catch (e) {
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
      toast.info("Please sign in to subscribe.");
      return;
    }
    const priceId = tier.priceId[period];
    setCheckingOut(tier.name);
    try {
      await openSubscribeCheckout({
        priceId,
        email: user.email,
        customData: { user_id: user.user_id, tier: tier.name.toLowerCase() },
        successUrl: `${window.location.origin}/welcome`,
        onComplete: () => navigate("/welcome"),
      });
    } catch (e) {
      toast.error("Checkout couldn't open. Please try again.");
    } finally {
      setCheckingOut(null);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-10" data-testid="subscribe-page">
      <div className="mb-8 text-center">
        <h1 className="font-fredoka text-4xl font-bold text-foreground sm:text-5xl">Choose your plan</h1>
        <p className="mt-3 font-nunito text-base text-muted-foreground">
          Support PixelGarage and unlock members-only perks. Cancel anytime.
        </p>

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
                  disabled={checkingOut === tier.name || !priceStr}
                  onClick={() => subscribe(tier)}
                  className={`inline-flex items-center justify-center gap-2 rounded-xl border-2 px-5 py-3 font-fredoka text-sm font-bold transition-opacity hover:opacity-90 disabled:opacity-50 ${
                    tier.highlight
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-foreground bg-foreground text-background"
                  }`}
                >
                  {checkingOut === tier.name ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                  Subscribe
                </button>
              </div>
            );
          })}
        </div>
      )}

      <p className="mt-8 text-center font-nunito text-xs text-muted-foreground" data-testid="subscribe-legal">
        Secure checkout via Paddle, our Merchant of Record. Taxes shown at checkout. Cancel anytime.
      </p>
    </div>
  );
}
