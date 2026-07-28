import { useState, useEffect } from "react";
import { Navigate, useSearchParams, Link } from "react-router-dom";
import { Loader2, MailCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { formatApiError } from "@/lib/api";
import { LOGO_SRC } from "@/lib/appEnv";
import PasswordStrength, { passwordWeakReason } from "@/components/PasswordStrength";

export default function AuthPage() {
  const { user, login, mfaVerify, register, resendVerification, forgotPassword, loginWithGoogle } = useAuth();
  const [params] = useSearchParams();
  const [mode, setMode] = useState(() => {
    if (params.get("mode") === "register") return "register";
    if (localStorage.getItem("pg-signup-intent")) {
      localStorage.removeItem("pg-signup-intent");
      return "register";
    }
    return "login";
  });

  // Keep the form mode in sync with the URL (?mode=register).
  useEffect(() => {
    if (params.get("mode") === "register") setMode("register");
  }, [params]);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  // Verification-pending: shown after register, or when login hits an
  // unverified account. Holds the email we sent the link to.
  const [pendingEmail, setPendingEmail] = useState("");
  const [resendMsg, setResendMsg] = useState("");
  const [resending, setResending] = useState(false);
  // Forgot-password sub-flow
  const [forgotOpen, setForgotOpen] = useState(false);
  const [forgotEmail, setForgotEmail] = useState("");
  const [forgotSent, setForgotSent] = useState(false);
  const [forgotBusy, setForgotBusy] = useState(false);
  const [agreedTerms, setAgreedTerms] = useState(false);
  // Admin MFA second step. Also enterable via ?mfa=1 (Google-login callback
  // hands off here when the account requires a second factor — the
  // HttpOnly mfa_pending cookie is already set server-side).
  const [mfaStep, setMfaStep] = useState(() => params.get("mfa") === "1");
  const [mfaCode, setMfaCode] = useState("");
  // Reset Link Rescue: timestamp of the last reset request + a "we already
  // sent it" note when the user taps resend again within the cooldown window.
  const [forgotSentAt, setForgotSentAt] = useState(0);
  const [forgotAgainMsg, setForgotAgainMsg] = useState("");
  const RESEND_COOLDOWN_MS = 60000;

  if (user && !user.is_guest) return <Navigate to="/home" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setResendMsg("");
    setBusy(true);
    try {
      if (mode === "login") {
        const res = await login(email, password);
        if (res && res.mfa_required) {
          setMfaStep(true);
          setBusy(false);
          return;
        }
      } else {
        const weak = passwordWeakReason(password, { email, name });
        if (weak) {
          setError(weak);
          setBusy(false);
          return;
        }
        if (!agreedTerms) {
          setError("Please agree to the Terms of Service and Privacy Policy to continue.");
          setBusy(false);
          return;
        }
        const res = await register(name, email, password, agreedTerms);
        setPendingEmail((res && res.email) || email);
      }
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (detail && typeof detail === "object" && detail.code === "email_unverified") {
        // Backend already re-sent a fresh link on this login attempt.
        setPendingEmail(email);
        setResendMsg(detail.message || "Please verify your email — we sent you a fresh link.");
      } else {
        setError(formatApiError(detail) || err.message);
      }
    } finally {
      setBusy(false);
    }
  };

  const doResend = async () => {
    setResending(true);
    setResendMsg("");
    try {
      await resendVerification(pendingEmail);
      setResendMsg("Sent! Check your inbox (and spam folder).");
    } catch {
      setResendMsg("Couldn't resend just now — please try again in a moment.");
    } finally {
      setResending(false);
    }
  };

  const submitForgot = async (e) => {
    e.preventDefault();
    setForgotBusy(true);
    try {
      await forgotPassword(forgotEmail);
    } catch {
      // Endpoint is intentionally generic — always show the same confirmation.
    } finally {
      setForgotBusy(false);
      setForgotSent(true);
      setForgotSentAt(Date.now());
    }
  };

  // Reset Link Rescue: on the confirmation screen, tapping "Resend" within the
  // cooldown shows a reassuring "already sent" note instead of firing again.
  const resendForgot = async () => {
    if (Date.now() - forgotSentAt < RESEND_COOLDOWN_MS) {
      setForgotAgainMsg(`We already sent a link to ${forgotEmail} — check your inbox (it can take a minute).`);
      return;
    }
    setForgotAgainMsg("");
    setForgotBusy(true);
    try {
      await forgotPassword(forgotEmail);
    } catch {
      /* generic */
    } finally {
      setForgotBusy(false);
      setForgotSentAt(Date.now());
      setForgotAgainMsg("Sent again — check your inbox.");
    }
  };

  const submitMfa = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await mfaVerify(mfaCode.trim());
      // success → the `user` effect redirects into the app
    } catch (err) {
      setError(formatApiError(err.response?.data?.detail) || err.message);
    } finally {
      setBusy(false);
    }
  };

  if (mfaStep) {
    return (
      <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
        <div className="w-full max-w-md" data-testid="mfa-step">
          <div className="mb-6 flex items-center justify-center gap-2">
            <img src={LOGO_SRC} alt="PixelGarage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
            <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </div>
          <div className="card-cozy px-6 py-8">
            <h1 className="mb-2 font-fredoka text-2xl font-bold text-foreground">Two-factor verification</h1>
            <p className="mb-5 font-nunito text-sm text-muted-foreground">
              Enter the 6-digit code from your authenticator app. You can also use a one-time recovery code.
            </p>
            <form onSubmit={submitMfa} className="flex flex-col gap-4">
              <input
                data-testid="mfa-code-input"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                autoFocus
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                placeholder="123456"
                className="input-cozy tracking-widest"
              />
              {error && (
                <p data-testid="mfa-error" className="font-nunito text-sm font-semibold text-destructive">{error}</p>
              )}
              <button
                data-testid="mfa-verify-btn"
                type="submit"
                disabled={busy || !mfaCode.trim()}
                className="btn-primary-cozy inline-flex items-center justify-center gap-2 px-6 py-3 disabled:opacity-60"
              >
                {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                Verify
              </button>
              <button
                data-testid="mfa-cancel"
                type="button"
                onClick={() => { setMfaStep(false); setMfaCode(""); setError(""); setPassword(""); }}
                className="font-nunito text-sm font-semibold text-muted-foreground underline-offset-2 transition-colors hover:text-foreground hover:underline"
              >
                Back to sign in
              </button>
            </form>
          </div>
        </div>
      </div>
    );
  }

  if (forgotOpen) {
    return (
      <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
        <div className="w-full max-w-md" data-testid="forgot-password">
          <div className="mb-6 flex items-center justify-center gap-2">
            <img src={LOGO_SRC} alt="PixelGarage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
            <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </div>
          <div className="card-cozy px-6 py-8">
            {forgotSent ? (
              <div className="text-center" data-testid="forgot-sent">
                <MailCheck className="mx-auto mb-4 h-12 w-12 text-primary" />
                <h1 className="mb-2 font-fredoka text-2xl font-bold text-foreground">Check your inbox</h1>
                <p className="mx-auto max-w-sm font-nunito text-sm text-muted-foreground">
                  If an account exists for <span className="font-bold text-foreground">{forgotEmail}</span>, we've sent a
                  password reset link. It expires in 1 hour.
                </p>
                {forgotAgainMsg && (
                  <p data-testid="forgot-again-msg" className="mt-4 font-nunito text-sm font-semibold text-primary">
                    {forgotAgainMsg}
                  </p>
                )}
                <button
                  data-testid="forgot-resend"
                  onClick={resendForgot}
                  disabled={forgotBusy}
                  className="mt-4 inline-flex items-center justify-center gap-2 font-nunito text-sm font-semibold text-foreground underline-offset-2 transition-colors hover:text-primary hover:underline disabled:opacity-60"
                >
                  {forgotBusy && <Loader2 className="h-4 w-4 animate-spin" />}
                  Didn't get it? Resend
                </button>
              </div>
            ) : (
              <>
                <h1 className="mb-2 font-fredoka text-2xl font-bold text-foreground">Reset your password</h1>
                <p className="mb-5 font-nunito text-sm text-muted-foreground">
                  Enter your email and we'll send you a link to set a new password.
                </p>
                <form onSubmit={submitForgot} className="flex flex-col gap-4">
                  <input
                    data-testid="forgot-email"
                    type="email"
                    className="input-cozy"
                    placeholder="Email"
                    value={forgotEmail}
                    onChange={(e) => setForgotEmail(e.target.value)}
                    required
                  />
                  <button
                    data-testid="forgot-submit"
                    type="submit"
                    disabled={forgotBusy}
                    className="btn-primary-cozy flex items-center justify-center gap-2 px-6 py-3.5 disabled:opacity-60"
                  >
                    {forgotBusy && <Loader2 className="h-4 w-4 animate-spin" />}
                    Send reset link
                  </button>
                </form>
              </>
            )}
            <button
              data-testid="forgot-back"
              onClick={() => { setForgotOpen(false); setForgotSent(false); setForgotEmail(""); setForgotAgainMsg(""); setForgotSentAt(0); }}
              className="mt-5 block w-full text-center font-nunito text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              ← Back to sign in
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (pendingEmail) {
    return (
      <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
        <div className="w-full max-w-md text-center" data-testid="verify-pending">
          <div className="mb-6 flex items-center justify-center gap-2">
            <img src={LOGO_SRC} alt="PixelGarage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
            <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </div>
          <div className="card-cozy px-6 py-10">
            <MailCheck className="mx-auto mb-4 h-14 w-14 text-primary" />
            <h1 className="mb-2 font-fredoka text-3xl font-bold text-foreground">Check your inbox</h1>
            <p className="mx-auto mb-1 max-w-sm font-nunito text-sm text-muted-foreground">
              We sent a verification link to
            </p>
            <p className="mb-5 font-fredoka text-base font-bold text-foreground">{pendingEmail}</p>
            <p className="mx-auto mb-6 max-w-sm font-nunito text-sm text-muted-foreground">
              Click the link in that email to activate your account. The link expires in 24 hours.
            </p>
            {resendMsg && (
              <p data-testid="resend-msg" className="mb-4 font-nunito text-sm font-semibold text-primary">
                {resendMsg}
              </p>
            )}
            <button
              data-testid="resend-verification-btn"
              onClick={doResend}
              disabled={resending}
              className="btn-primary-cozy mx-auto flex items-center justify-center gap-2 px-6 py-3 disabled:opacity-60"
            >
              {resending && <Loader2 className="h-4 w-4 animate-spin" />}
              Resend email
            </button>
            <button
              data-testid="verify-back-btn"
              onClick={() => { setPendingEmail(""); setMode("login"); setError(""); }}
              className="mt-4 block w-full text-center font-nunito text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              ← Back to sign in
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center px-4 pt-10 pb-40 sm:pb-10">
      <div className="w-full max-w-md">
        <div className="mb-8 flex items-center gap-2">
          <img
            src={LOGO_SRC}
            alt="PixelGarage"
            className="h-10 w-10 rounded-xl border-2 border-border object-cover"
          />
          <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
            Pixel<span className="text-primary">Garage</span>
          </span>
        </div>

        <p className="mb-2 font-vt323 text-lg uppercase tracking-widest text-primary">
          {mode === "login" ? "welcome back" : "create your profile"}
        </p>
        <h1 className="mb-8 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
          {mode === "login" ? "Start your engines" : "Start collecting"}
        </h1>

        <div className="mb-6 flex gap-3">
          {[
            ["login", "Sign In"],
            ["register", "Register"],
          ].map(([m, label]) => (
            <button
              key={m}
              data-testid={`tab-${m}`}
              onClick={() => {
                setMode(m);
                setError("");
              }}
              className={`px-5 py-2.5 ${
                mode === m ? "btn-primary-cozy" : "btn-ghost-cozy"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <form onSubmit={submit} className="flex flex-col gap-4">
          {mode === "register" && (
            <input
              data-testid="input-name"
              className="input-cozy"
              placeholder="Driver name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          )}
          <input
            data-testid="input-email"
            type="email"
            name="email"
            autoComplete="email"
            className="input-cozy"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <input
            data-testid="input-password"
            type="password"
            name="password"
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            className="input-cozy"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          {mode === "register" && (
            <PasswordStrength password={password} email={email} name={name} />
          )}
          {mode === "register" && (
            <label className="flex items-start gap-2 font-nunito text-sm text-muted-foreground" data-testid="agree-terms-label">
              <input
                type="checkbox"
                data-testid="agree-terms-checkbox"
                checked={agreedTerms}
                onChange={(e) => setAgreedTerms(e.target.checked)}
                className="mt-0.5 h-4 w-4 shrink-0 accent-primary"
              />
              <span>
                I agree to the{" "}
                <Link to="/terms" target="_blank" rel="noreferrer" className="font-semibold text-primary underline">Terms of Service</Link>{" "}
                and{" "}
                <Link to="/privacy" target="_blank" rel="noreferrer" className="font-semibold text-primary underline">Privacy Policy</Link>.
              </span>
            </label>
          )}
          {mode === "login" && (
            <button
              type="button"
              data-testid="forgot-password-link"
              onClick={() => { setForgotOpen(true); setForgotEmail(email); setForgotSent(false); }}
              className="-mt-1 self-end font-nunito text-sm font-semibold text-primary transition-opacity hover:opacity-80"
            >
              Forgot password?
            </button>
          )}

          {error && (
            <p data-testid="auth-error" className="font-nunito text-sm font-semibold text-destructive">
              {error}
            </p>
          )}

          <button
            data-testid="auth-submit"
            type="submit"
            disabled={busy}
            className="btn-primary-cozy flex items-center justify-center gap-2 px-6 py-3.5 text-base disabled:opacity-60"
          >
            {busy && <Loader2 className="h-4 w-4 animate-spin" />}
            {mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>

        <div className="my-6 flex items-center gap-3">
          <div className="h-0.5 flex-1 rounded bg-border" />
          <span className="font-vt323 text-base uppercase tracking-widest text-muted-foreground">
            or
          </span>
          <div className="h-0.5 flex-1 rounded bg-border" />
        </div>

        <button
          data-testid="google-login-btn"
          onClick={() => {
            if (mode === "register" && !agreedTerms) {
              setError("Please agree to the Terms of Service and Privacy Policy to continue.");
              return;
            }
            loginWithGoogle();
          }}
          className="btn-ghost-cozy flex w-full items-center justify-center gap-3 px-6 py-3.5 text-base disabled:opacity-60"
          disabled={mode === "register" && !agreedTerms}
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24">
            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.27-4.74 3.27-8.1z" />
            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z" />
            <path fill="#FBBC05" d="M5.84 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.18a11 11 0 0 0 0 9.88l3.66-2.84z" />
            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84C6.71 7.3 9.14 5.38 12 5.38z" />
          </svg>
          Continue with Google
        </button>

        <Link
          to="/home"
          data-testid="back-to-browsing"
          className="mt-6 block text-center font-nunito text-sm text-muted-foreground transition-colors hover:text-foreground"
        >
          ← Back to browsing
        </Link>
      </div>
    </div>
  );
}
