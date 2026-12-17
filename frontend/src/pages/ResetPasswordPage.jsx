import { useState, useMemo } from "react";
import { useSearchParams, Link, useNavigate } from "react-router-dom";
import { Loader2, KeyRound, CheckCircle2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { formatApiError } from "@/lib/api";
import { LOGO_SRC } from "@/lib/appEnv";
import { useNoReferrer } from "@/lib/useNoReferrer";
import PasswordStrength, { passwordWeakReason } from "@/components/PasswordStrength";

export default function ResetPasswordPage() {
  useNoReferrer();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { resetPassword } = useAuth();
  const token = useMemo(() => params.get("token") || "", [params]);
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    const weak = passwordWeakReason(password);
    if (weak) {
      setError(weak);
      return;
    }
    if (password !== confirm) {
      setError("Passwords don't match.");
      return;
    }
    setBusy(true);
    try {
      await resetPassword(token, password);
      setDone(true);
      setTimeout(() => navigate("/login", { replace: true }), 2200);
    } catch (err) {
      setError(formatApiError(err.response?.data?.detail) || "This reset link is invalid or has expired.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md" data-testid="reset-password-page">
        <div className="mb-6 flex items-center justify-center gap-2">
          <img src={LOGO_SRC} alt="Art Garage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
          <span className="font-fredoka text-page font-bold tracking-tight text-foreground">
            Art <span className="text-primary">Garage</span>
          </span>
        </div>
        <div className="card-cozy px-6 py-8">
          {done ? (
            <div className="text-center" data-testid="reset-success">
              <CheckCircle2 className="mx-auto mb-4 icon-feature text-muted-foreground" />
              <h1 className="mb-2 font-fredoka text-page font-bold text-foreground">Password Updated!</h1>
              <p className="font-nunito text-body text-muted-foreground">Taking you to sign in…</p>
            </div>
          ) : !token ? (
            <div className="text-center" data-testid="reset-no-token">
              <h1 className="mb-2 font-fredoka text-page font-bold text-foreground">Link Problem</h1>
              <p className="mb-6 font-nunito text-body text-muted-foreground">This reset link is incomplete. Open the full link from your email.</p>
              <Link to="/login" className="btn-primary-cozy btn-md">Go to sign in</Link>
            </div>
          ) : (
            <>
              <div className="mb-4 flex items-center gap-2">
                <KeyRound className="icon-xl text-muted-foreground" />
                <h1 className="font-fredoka text-page font-bold text-foreground">Choose a New Password</h1>
              </div>
              <form onSubmit={submit} className="flex flex-col gap-4">
                <input
                  data-testid="reset-password-input"
                  type="password"
                  autoComplete="new-password"
                  className="input-cozy"
                  placeholder="New password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
                <PasswordStrength password={password} />
                <input
                  data-testid="reset-confirm-input"
                  type="password"
                  autoComplete="new-password"
                  className="input-cozy"
                  placeholder="Confirm new password"
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                  required
                />
                {error && (
                  <p data-testid="reset-error" className="font-nunito text-body font-semibold text-destructive">{error}</p>
                )}
                <button
                  data-testid="reset-submit"
                  type="submit"
                  disabled={busy}
                  className="btn-primary-cozy btn-md disabled:opacity-60"
                >
                  {busy && <Loader2 className="icon-md animate-spin" />}
                  Update password
                </button>
              </form>
              <Link
                to="/login"
                className="mt-5 block text-center font-nunito text-body text-muted-foreground transition-colors hover:text-foreground"
              >
                ← Back to sign in
              </Link>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
