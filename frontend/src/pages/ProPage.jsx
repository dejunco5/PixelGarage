import { useState, useEffect, useCallback } from "react";
import { useSearchParams, useNavigate, Link } from "react-router-dom";
import { toast } from "sonner";
import { Crown, Check, Loader2, Sparkles } from "lucide-react";
import api from "@/lib/api";
import { openPaddleCheckout } from "@/lib/paddle";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import PageHeader from "@/components/PageHeader";

const PERKS = [
  "Remove all ads",
  "Support the app's running costs",
  "Priority for future Pro-only sprite styles",
];

export default function ProPage() {
  const { user, checkAuth } = useAuth();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const { promptSignup } = useSignupPrompt();
  const [busy, setBusy] = useState(false);
  const [polling, setPolling] = useState(false);

  const sessionId = params.get("session_id");

  const pollStatus = useCallback(
    async (sid, attempt = 0) => {
      if (attempt > 8) {
        setPolling(false);
        toast.error("Payment status check timed out. If charged, refresh in a moment.");
        return;
      }
      try {
        const { data } = await api.get(`/payments/status/${sid}`);
        if (data.payment_status === "paid") {
          setPolling(false);
          await checkAuth();
          toast.success(
            data.is_supporter
              ? "You're a PixelGarage Supporter! Thank you — your Golden Cruiser avatar and gold ring are unlocked."
              : "Welcome to PixelGarage Pro! Ads are now removed."
          );
          setParams({}, { replace: true });
          return;
        }
        if (data.status === "expired") {
          setPolling(false);
          toast.error("Checkout session expired. Please try again.");
          setParams({}, { replace: true });
          return;
        }
      } catch {
        /* keep polling */
      }
      setTimeout(() => pollStatus(sid, attempt + 1), 2000);
    },
    [checkAuth, setParams]
  );

  useEffect(() => {
    if (sessionId) {
      setPolling(true);
      pollStatus(sessionId);
    }
  }, [sessionId, pollStatus]);

  const upgrade = async () => {
    if (user?.is_guest) {
      promptSignup("Create a free account first — then you can go Pro to remove ads.");
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.post("/payments/checkout", {
        package_id: "pro_monthly",
        origin_url: window.location.origin,
      });
      await openPaddleCheckout(data.transaction_id, () => {
        setParams({ session_id: data.session_id }, { replace: true });
      });
    } catch (e) {
      toast.error("Couldn't start checkout. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const isPro = user?.is_pro;

  return (
    <div data-testid="pro-page" className="mx-auto max-w-lg">
      <PageHeader
        icon={Crown}
        title="PixelGarage Pro"
        subtitle="An ad-free garage and members-only perks."
        testid="pro-header"
      />

      {polling ? (
        <div className="card-cozy flex flex-col items-center gap-3 p-10 text-center">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="font-fredoka text-lg font-semibold text-foreground">
            Confirming your payment…
          </p>
          <p className="font-nunito text-sm text-muted-foreground">
            This only takes a moment.
          </p>
        </div>
      ) : isPro ? (
        <div data-testid="pro-active" className="card-cozy flex flex-col items-center gap-4 p-10 text-center">
          <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            <Sparkles className="h-8 w-8" />
          </span>
          <p className="font-fredoka text-2xl font-bold text-foreground">You're Pro!</p>
          <p className="font-nunito text-sm text-muted-foreground">
            Ads are off across the whole app.
            {user.pro_until && (
              <> Your Pro pass is active until{" "}
                <span className="font-semibold text-foreground">
                  {new Date(user.pro_until).toLocaleDateString()}
                </span>.
              </>
            )}
          </p>
          <button onClick={upgrade} disabled={busy} className="btn-ghost-cozy mt-2 px-6 py-3 text-sm disabled:opacity-50">
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : "Extend by 30 days"}
          </button>
        </div>
      ) : (
        <div className="card-cozy p-8">
          <div className="flex items-end gap-1">
            <span className="font-fredoka text-5xl font-bold text-foreground">$5.99</span>
            <span className="mb-2 font-nunito text-sm text-muted-foreground">/ 30 days</span>
          </div>
          <p className="mt-1 font-nunito text-sm text-muted-foreground">
            A renewable monthly pass — pay again anytime to extend.
          </p>

          <ul className="mt-6 flex flex-col gap-3">
            {PERKS.map((p) => (
              <li key={p} className="flex items-center gap-3 font-nunito text-sm text-foreground">
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary/15 text-primary">
                  <Check className="h-4 w-4" />
                </span>
                {p}
              </li>
            ))}
          </ul>

          <button
            data-testid="upgrade-btn"
            onClick={upgrade}
            disabled={busy}
            className="btn-primary-cozy mt-8 flex w-full items-center justify-center gap-2 px-6 py-3.5 text-base disabled:opacity-60"
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Crown className="h-4 w-4" />}
            {user?.is_guest ? "Create a free account to go Pro" : "Upgrade to Pro"}
          </button>
          <p className="mt-3 text-center font-nunito text-xs text-muted-foreground">
            {user?.is_guest
              ? "Pro removes ads. First create your free account — then upgrade anytime."
              : "Secure checkout via Paddle, our Merchant of Record. No card details are stored by us."}
          </p>
          <p className="mt-2 text-center font-nunito text-xs text-muted-foreground" data-testid="pro-legal-links">
            One-time purchase for 30 days of Pro (does not auto-renew). By continuing you agree to our{" "}
            <Link to="/terms" target="_blank" rel="noreferrer" className="font-semibold text-primary underline">Terms</Link>{" "}
            and{" "}
            <Link to="/privacy" target="_blank" rel="noreferrer" className="font-semibold text-primary underline">Privacy Policy</Link>.
          </p>
        </div>
      )}
    </div>
  );
}
