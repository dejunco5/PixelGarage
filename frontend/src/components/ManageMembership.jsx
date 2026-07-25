import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Crown, Heart, ShieldCheck, Loader2, Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { Switch } from "@/components/ui/switch";
import { openPaddleCheckout } from "@/lib/paddle";
import api from "@/lib/api";

const MIN = 9.99;

const fmtDate = (d) => (d ? new Date(d).toLocaleDateString() : null);

function AmountField({ amount, setAmount, disabled }) {
  return (
    <div className="flex items-center gap-2 rounded-xl border-2 border-border bg-background px-3">
      <span className="font-fredoka text-lg font-bold text-muted-foreground">$</span>
      <input
        data-testid="supporter-amount-input"
        type="number"
        min={MIN}
        step="0.01"
        value={amount}
        disabled={disabled}
        onChange={(e) => setAmount(e.target.value)}
        className="w-24 bg-transparent py-2.5 font-fredoka text-lg font-bold text-foreground outline-none"
      />
      <span className="font-nunito text-xs text-muted-foreground">/ 30 days · min ${MIN.toFixed(2)}</span>
    </div>
  );
}

export default function ManageMembership() {
  const { user, checkAuth } = useAuth();
  const navigate = useNavigate();
  const [amount, setAmount] = useState("9.99");
  const [busy, setBusy] = useState(false);
  const [renewBusy, setRenewBusy] = useState(false);

  const isAdmin = user?.is_admin;
  const isSupporter = user?.is_supporter;
  const isPro = user?.is_pro;

  const startSupporter = async () => {
    const amt = Math.round(parseFloat(amount) * 100) / 100;
    if (!(amt >= MIN)) {
      toast.error(`The minimum Supporter amount is $${MIN.toFixed(2)}.`);
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.post("/payments/checkout", {
        package_id: "supporter_monthly",
        origin_url: window.location.origin,
        amount: amt,
      });
      await openPaddleCheckout(data.transaction_id, () => {
        navigate(`/pro?session_id=${data.session_id}`);
      });
    } catch {
      toast.error("Couldn't start checkout. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const setRenew = async (v) => {
    setRenewBusy(true);
    try {
      await api.post("/membership/renewal", { renew: v });
      await checkAuth();
      toast.success(
        v
          ? "Renewal reminders on — we'll nudge you before your Supporter pass lapses."
          : "Switched off — your Supporter perks stay active until they expire, then you drop back to Pro-level."
      );
    } catch {
      toast.error("Couldn't update that. Please try again.");
    } finally {
      setRenewBusy(false);
    }
  };

  // --- Admin: everything included ---
  if (isAdmin) {
    return (
      <div data-testid="manage-membership" className="card-cozy p-5">
        <div className="flex items-start gap-3">
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-secondary/15 text-secondary">
            <ShieldCheck className="h-5 w-5" />
          </span>
          <div>
            <h3 className="font-fredoka text-base font-bold text-foreground">
              Admin <span data-testid="membership-plan-label" className="text-secondary">· all perks included</span>
            </h3>
            <p className="max-w-md font-nunito text-sm text-muted-foreground">
              You have every Pro and Supporter perk, plus the exclusive Chrome Warden avatar and teal ring.
              Pick it from Edit profile → Special avatars.
            </p>
          </div>
        </div>
      </div>
    );
  }

  // --- Supporter: active, with renewal control + top-up ---
  if (isSupporter) {
    return (
      <div data-testid="manage-membership" className="card-cozy p-5">
        <div className="mb-4 flex items-start gap-3">
          <span
            className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl"
            style={{ background: "rgba(245,179,1,0.16)", color: "#b07d00" }}
          >
            <Heart className="h-5 w-5" />
          </span>
          <div>
            <h3 className="font-fredoka text-base font-bold text-foreground">
              Supporter <span data-testid="membership-plan-label" style={{ color: "#b07d00" }}>· thank you!</span>
            </h3>
            <p className="max-w-md font-nunito text-sm text-muted-foreground">
              Every Pro perk, plus the Golden Cruiser avatar, gold ring and Supporter badge.
              {user?.supporter_until && (
                <> Active until <span className="font-semibold text-foreground">{fmtDate(user.supporter_until)}</span>.</>
              )}
            </p>
          </div>
        </div>

        {/* Renewal control (downgrade path) */}
        <div className="mb-4 flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted/40 px-4 py-3">
          <div>
            <p className="font-fredoka text-sm font-semibold text-foreground">Renewal reminders</p>
            <p className="max-w-sm font-nunito text-xs text-muted-foreground">
              Passes are prepaid and never auto-charge. Turn this off to stop reminders and let your
              Supporter perks lapse naturally — you'll keep them until {fmtDate(user?.supporter_until) || "they expire"}.
            </p>
          </div>
          <Switch
            data-testid="supporter-renew-toggle"
            checked={user?.supporter_renew !== false}
            disabled={renewBusy}
            onCheckedChange={setRenew}
          />
        </div>

        {/* Top-up */}
        <p className="mb-2 font-fredoka text-sm font-semibold text-foreground">Chip in again to extend</p>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <AmountField amount={amount} setAmount={setAmount} disabled={busy} />
          <button
            data-testid="supporter-topup-btn"
            onClick={startSupporter}
            disabled={busy}
            className="btn-primary-cozy flex items-center justify-center gap-2 px-5 py-2.5 text-sm disabled:opacity-60"
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Heart className="h-4 w-4" />}
            Extend Supporter
          </button>
        </div>
      </div>
    );
  }

  // --- Pro (not supporter): show status + upgrade to Supporter ---
  if (isPro) {
    return (
      <div data-testid="manage-membership" className="card-cozy p-5">
        <div className="mb-4 flex items-start gap-3">
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <Crown className="h-5 w-5" />
          </span>
          <div>
            <h3 className="font-fredoka text-base font-bold text-foreground">
              Pro <span data-testid="membership-plan-label" className="text-primary">· active</span>
            </h3>
            <p className="max-w-md font-nunito text-sm text-muted-foreground">
              Ads are off.
              {user?.pro_until && (
                <> Active until <span className="font-semibold text-foreground">{fmtDate(user.pro_until)}</span>.</>
              )}
            </p>
          </div>
        </div>

        <div className="rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 p-4">
          <p className="flex items-center gap-1.5 font-fredoka text-sm font-bold text-foreground">
            <Sparkles className="h-4 w-4 text-primary" /> Upgrade to Supporter
          </p>
          <p className="mb-3 mt-1 max-w-md font-nunito text-sm text-muted-foreground">
            Contribute more to keep PixelGarage running — unlock the Golden Cruiser avatar, a gold ring and
            the Supporter badge. Pay what feels right.
          </p>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <AmountField amount={amount} setAmount={setAmount} disabled={busy} />
            <button
              data-testid="upgrade-supporter-btn"
              onClick={startSupporter}
              disabled={busy}
              className="btn-primary-cozy flex items-center justify-center gap-2 px-5 py-2.5 text-sm disabled:opacity-60"
            >
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Heart className="h-4 w-4" />}
              Become a Supporter
            </button>
          </div>
        </div>
      </div>
    );
  }

  // --- Free: two paths ---
  return (
    <div data-testid="manage-membership" className="card-cozy flex flex-col gap-5 p-5">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-muted text-muted-foreground">
          <Crown className="h-5 w-5" />
        </span>
        <div>
          <h3 className="font-fredoka text-base font-bold text-foreground">
            Free plan <span data-testid="membership-plan-label" className="text-muted-foreground">· unlimited scans</span>
          </h3>
          <p className="max-w-md font-nunito text-sm text-muted-foreground">
            Go ad-free and back the app with Pro.
          </p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {/* Pro */}
        <div className="flex flex-col rounded-xl border-2 border-border bg-muted/30 p-4">
          <p className="flex items-center gap-1.5 font-fredoka text-base font-bold text-foreground">
            <Crown className="h-4 w-4 text-primary" /> Pro
          </p>
          <p className="mt-0.5 font-fredoka text-2xl font-bold text-foreground">$5.99<span className="font-nunito text-sm text-muted-foreground"> / 30 days</span></p>
          <p className="mb-3 mt-1 flex-1 font-nunito text-sm text-muted-foreground">
            An ad-free garage.
          </p>
          <button
            data-testid="go-pro-btn"
            onClick={() => navigate("/pro")}
            className="btn-ghost-cozy px-4 py-2.5 text-sm"
          >
            Go Pro
          </button>
        </div>

        {/* Supporter */}
        <div className="flex flex-col rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 p-4">
          <p className="flex items-center gap-1.5 font-fredoka text-base font-bold text-foreground">
            <Heart className="h-4 w-4" style={{ color: "#b07d00" }} /> Supporter
          </p>
          <p className="mt-0.5 font-fredoka text-2xl font-bold text-foreground">${MIN.toFixed(2)}+<span className="font-nunito text-sm text-muted-foreground"> / 30 days</span></p>
          <p className="mb-3 mt-1 flex-1 font-nunito text-sm text-muted-foreground">
            Everything in Pro + Golden Cruiser avatar, gold ring & Supporter badge.
          </p>
          <div className="flex flex-col gap-2">
            <AmountField amount={amount} setAmount={setAmount} disabled={busy} />
            <button
              data-testid="become-supporter-btn"
              onClick={startSupporter}
              disabled={busy}
              className="btn-primary-cozy flex items-center justify-center gap-2 px-4 py-2.5 text-sm disabled:opacity-60"
            >
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Heart className="h-4 w-4" />}
              Become a Supporter
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
