import { useState, useEffect, useRef } from "react";
import { useSearchParams, useNavigate, Link } from "react-router-dom";
import { Loader2, MailCheck, MailX } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { formatApiError } from "@/lib/api";
import { LOGO_SRC } from "@/lib/appEnv";
import { useNoReferrer } from "@/lib/useNoReferrer";

export default function VerifyEmailPage() {
  useNoReferrer();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { verifyEmail } = useAuth();
  const [status, setStatus] = useState("verifying"); // verifying | success | error
  const [error, setError] = useState("");
  const ran = useRef(false);
  const timer = useRef(null);

  useEffect(() => {
    if (ran.current) return;
    ran.current = true;
    const token = params.get("token");
    if (!token) {
      setStatus("error");
      setError("This verification link is missing its token.");
      return;
    }
    verifyEmail(token)
      .then((data) => {
        setStatus("success");
        timer.current = setTimeout(() => navigate(data?.login_required ? "/login" : "/home", { replace: true }), 1400);
      })
      .catch((err) => {
        setStatus("error");
        setError(formatApiError(err.response?.data?.detail) || "This verification link is invalid or has expired.");
      });
  }, [params, verifyEmail, navigate]);

  // Leaving the page cancels the pending redirect.
  useEffect(() => () => clearTimeout(timer.current), []);

  return (
    <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md text-center" data-testid="verify-email-page">
        <div className="mb-6 flex items-center justify-center gap-2">
          <img src={LOGO_SRC} alt="Art Garage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
          <span className="font-fredoka text-page font-bold tracking-tight text-foreground">
            Art <span className="text-primary">Garage</span>
          </span>
        </div>
        <div className="card-cozy px-6 py-12">
          {status === "verifying" && (
            <>
              <Loader2 className="mx-auto mb-4 icon-feature animate-spin text-muted-foreground" />
              <h1 className="font-fredoka text-page font-bold text-foreground">Verifying Your Email…</h1>
            </>
          )}
          {status === "success" && (
            <>
              <MailCheck className="mx-auto mb-4 icon-feature text-muted-foreground" />
              <h1 data-testid="verify-success" className="mb-2 font-fredoka text-page font-bold text-foreground">
                You're All Set!
              </h1>
              <p className="font-nunito text-body text-muted-foreground">
                Your email is verified. Taking you to your garage…
              </p>
            </>
          )}
          {status === "error" && (
            <>
              <MailX className="mx-auto mb-4 icon-feature text-destructive" />
              <h1 data-testid="verify-error" className="mb-2 font-fredoka text-page font-bold text-foreground">
                Link Problem
              </h1>
              <p className="mx-auto mb-6 max-w-sm font-nunito text-body text-muted-foreground">{error}</p>
              <Link to="/login" data-testid="verify-error-signin" className="btn-primary-cozy btn-md">
                Go to sign in
              </Link>
              <p className="mt-3 font-nunito text-detail text-muted-foreground">
                Tip: try signing in — we'll send you a fresh link automatically.
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
