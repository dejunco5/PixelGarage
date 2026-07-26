import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Crown, Heart, ShieldCheck, Loader2, ExternalLink, ArrowUpRight } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import api from "@/lib/api";

const fmtDate = (d) => (d ? new Date(d).toLocaleDateString() : null);

export default function ManageMembership() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [portalBusy, setPortalBusy] = useState(false);

  const isAdmin = user?.is_admin;
  const isSupporter = user?.is_supporter;
  const isPro = user?.is_pro;
  const hasPaddleSub = !!user?.paddle_customer_id;

  const openPortal = async () => {
    setPortalBusy(true);
    try {
      const { data } = await api.post("/payments/portal");
      if (data?.url) window.location.href = data.url;
      else toast.error("Couldn't open the billing portal. Please try again.");
    } catch (e) {
      toast.error(
        e?.response?.status === 404
          ? "No active subscription to manage yet."
          : "Couldn't open the billing portal. Please try again."
      );
    } finally {
      setPortalBusy(false);
    }
  };

  const ManageBtn = () =>
    hasPaddleSub ? (
      <button
        data-testid="membership-manage-btn"
        onClick={openPortal}
        disabled={portalBusy}
        className="btn-ghost-cozy flex items-center justify-center gap-2 px-5 py-2.5 text-sm disabled:opacity-60"
      >
        {portalBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ExternalLink className="h-4 w-4" />}
        Manage / cancel subscription
      </button>
    ) : null;

  const ChangePlanBtn = ({ label = "Change plan" }) => (
    <button
      data-testid="membership-change-plan-btn"
      onClick={() => navigate("/subscribe")}
      className="btn-primary-cozy flex items-center justify-center gap-2 px-5 py-2.5 text-sm"
    >
      <ArrowUpRight className="h-4 w-4" /> {label}
    </button>
  );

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
              You have every Pro and Supporter perk. There's nothing to subscribe to.
            </p>
          </div>
        </div>
      </div>
    );
  }

  // --- Supporter (top tier) ---
  if (isSupporter) {
    return (
      <div data-testid="manage-membership" className="card-cozy flex flex-col gap-4 p-5">
        <div className="flex items-start gap-3">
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
              Every Pro perk, plus the Supporter badge.
              {user?.supporter_until && (
                <> Renews / active until <span className="font-semibold text-foreground">{fmtDate(user.supporter_until)}</span>.</>
              )}
            </p>
          </div>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <ChangePlanBtn label="Change plan" />
          <ManageBtn />
        </div>
      </div>
    );
  }

  // --- Pro (not supporter) ---
  if (isPro) {
    return (
      <div data-testid="manage-membership" className="card-cozy flex flex-col gap-4 p-5">
        <div className="flex items-start gap-3">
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
                <> Renews / active until <span className="font-semibold text-foreground">{fmtDate(user.pro_until)}</span>.</>
              )}{" "}
              Upgrade to Supporter for a badge and more.
            </p>
          </div>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <ChangePlanBtn label="Upgrade to Supporter" />
          <ManageBtn />
        </div>
      </div>
    );
  }

  // --- Free ---
  return (
    <div data-testid="manage-membership" className="card-cozy flex flex-col gap-4 p-5">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-muted text-muted-foreground">
          <Crown className="h-5 w-5" />
        </span>
        <div>
          <h3 className="font-fredoka text-base font-bold text-foreground">
            Free plan <span data-testid="membership-plan-label" className="text-muted-foreground">· unlimited scans</span>
          </h3>
          <p className="max-w-md font-nunito text-sm text-muted-foreground">
            Go ad-free and back the app with Pro or Supporter. Cancel anytime.
          </p>
        </div>
      </div>
      <div className="flex flex-col gap-2 sm:flex-row">
        <ChangePlanBtn label="See plans" />
      </div>
    </div>
  );
}
