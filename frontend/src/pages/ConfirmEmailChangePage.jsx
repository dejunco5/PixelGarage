import { useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Loader2, MailCheck, MailX, ShieldCheck } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { LOGO_SRC } from "@/lib/appEnv";
import { useNoReferrer } from "@/lib/useNoReferrer";

// Landing page for email-change links: ?token= confirms, ?cancel= cancels.
export default function ConfirmEmailChangePage() {
  useNoReferrer();
  const [params] = useSearchParams();
  const { checkAuth, user } = useAuth();
  const token = params.get("token");
  const cancel = params.get("cancel");
  // Nothing happens until the person presses the button, so email link scanners can't act on the link.
  const [status, setStatus] = useState(token || cancel ? "ask" : "error"); // ask | working | confirmed | cancelled | error
  const [message, setMessage] = useState(token || cancel ? "" : "This link is missing its code.");

  const submit = () => {
    setStatus("working");
    const req = token
      ? api.post("/auth/confirm-email-change", { token })
      : api.post("/auth/cancel-email-change", { token: cancel });
    req
      .then(({ data }) => {
        setStatus(token ? "confirmed" : "cancelled");
        if (token) {
          setMessage(data?.email || "");
          checkAuth?.().catch(() => {});
        }
      })
      .catch((err) => {
        setStatus("error");
        setMessage(formatApiError(err.response?.data?.detail) || "This link is invalid or has expired.");
      });
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md text-center" data-testid="confirm-email-change-page">
        <div className="mb-6 flex items-center justify-center gap-2">
          <img src={LOGO_SRC} alt="PixelGarage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
          <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
            Pixel<span className="text-primary">Garage</span>
          </span>
        </div>
        <div className="card-cozy px-6 py-12">
          {status === "ask" && (
            <>
              {token ? <MailCheck className="mx-auto mb-4 h-14 w-14 text-primary" /> : <ShieldCheck className="mx-auto mb-4 h-14 w-14 text-primary" />}
              <h1 className="mb-2 font-fredoka text-2xl font-bold text-foreground">
                {token ? "Confirm your new email?" : "Cancel this email change?"}
              </h1>
              <p className="mb-6 font-nunito text-sm text-muted-foreground">
                {token
                  ? "Press the button to switch your PixelGarage sign-in email to this address."
                  : "Press the button to stop the change. Your email will stay the same."}
              </p>
              <button type="button" onClick={submit} data-testid={token ? "email-change-confirm-btn" : "email-change-cancel-btn"} className="btn-primary-cozy inline-block px-6 py-3">
                {token ? "Confirm new email" : "Yes, cancel it"}
              </button>
            </>
          )}
          {status === "working" && (
            <>
              <Loader2 className="mx-auto mb-4 h-12 w-12 animate-spin text-primary" />
              <h1 className="font-fredoka text-2xl font-bold text-foreground">One moment…</h1>
            </>
          )}
          {status === "confirmed" && (
            <>
              <MailCheck className="mx-auto mb-4 h-14 w-14 text-primary" />
              <h1 data-testid="email-change-confirmed" className="mb-2 font-fredoka text-3xl font-bold text-foreground">
                Email updated!
              </h1>
              <p className="mb-6 font-nunito text-sm text-muted-foreground">
                Your account now uses <strong className="text-foreground">{message}</strong>. Use it next time you sign in.
              </p>
              <Link to="/profile" data-testid="email-change-go-profile" className="btn-primary-cozy inline-block px-6 py-3">
                Back to my profile
              </Link>
            </>
          )}
          {status === "cancelled" && (
            <>
              <ShieldCheck className="mx-auto mb-4 h-14 w-14 text-primary" />
              <h1 data-testid="email-change-cancelled" className="mb-2 font-fredoka text-3xl font-bold text-foreground">
                Change cancelled
              </h1>
              <p className="mb-6 font-nunito text-sm text-muted-foreground">
                Your email stays the same. If you didn't request this, change your password now to keep your account safe.
              </p>
              <Link to={user && !user.is_guest ? "/settings" : "/login?forgot=1"} data-testid="email-change-reset-password" className="btn-primary-cozy inline-block px-6 py-3">
                Change my password
              </Link>
            </>
          )}
          {status === "error" && (
            <>
              <MailX className="mx-auto mb-4 h-14 w-14 text-destructive" />
              <h1 data-testid="email-change-error" className="mb-2 font-fredoka text-2xl font-bold text-foreground">
                Link problem
              </h1>
              <p className="mx-auto mb-6 max-w-sm font-nunito text-sm text-muted-foreground">{message}</p>
              <Link to="/settings" className="btn-primary-cozy inline-block px-6 py-3">Go to settings</Link>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
