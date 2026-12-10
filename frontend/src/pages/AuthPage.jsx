import { useState, useEffect } from "react";
import { Navigate, useSearchParams, Link } from "react-router-dom";
import { Loader2, MailCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import api, { formatApiError } from "@/lib/api";
import EmailUnavailableNotice from "@/components/EmailUnavailableNotice";
import { LOGO_SRC } from "@/lib/appEnv";
import PasswordStrength, { passwordWeakReason } from "@/components/PasswordStrength";
import LegalModal from "@/components/LegalModal";

export default function AuthPage() {
  const { user, login, mfaVerify, register, resendVerification, forgotPassword } = useAuth();
  // Shown inline (never a navigation) so agreeing to the terms can't wipe out
  // a half-filled sign-up form — see LegalModal.
  const [legalDoc, setLegalDoc] = useState(null);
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
  const [forgotOpen, setForgotOpen] = useState(() => params.get("forgot") === "1");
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
  const [emailDown, setEmailDown] = useState(false);
  const [forgotError, setForgotError] = useState("");

  useEffect(() => {
    api.get("/auth/email-status").then(({ data }) => setEmailDown(!data.available)).catch(() => {});
  }, []);

  const unavailableMsg = (err) => {
    const d = err?.response?.data?.detail;
    if (d && typeof d === "object" && d.code === "email_unavailable") {
      setEmailDown(true);
      return d.message;
    }
    return null;
  };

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
          setError("Please confirm you're 18 or older and agree to the Terms of Service and Privacy Policy to continue.");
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
      } else if (detail && typeof detail === "object" && detail.message) {
        if (detail.code === "email_unavailable") setEmailDown(true);
        setError(detail.message);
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
    } catch (err) {
      setResendMsg(unavailableMsg(err) || "Couldn't resend just now — please try again in a moment.");
    } finally {
      setResending(false);
    }
  };

  const submitForgot = async (e) => {
    e.preventDefault();
    setForgotBusy(true);
    setForgotError("");
    try {
      await forgotPassword(forgotEmail);
    } catch (err) {
      const msg = unavailableMsg(err);
      if (msg) {
        setForgotError(msg);
        setForgotBusy(false);
        return;
      }
      // Otherwise intentionally generic — always show the same confirmation.
    }
    setForgotBusy(false);
    setForgotSent(true);
    setForgotSentAt(Date.now());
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
    } catch (err) {
      const msg = unavailableMsg(err);
      if (msg) setForgotAgainMsg(msg);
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
            <img src={LOGO_SRC} alt="Art Garage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
            <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
              Art <span className="text-primary">Garage</span>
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
                inputMode="text"
                autoCapitalize="none"
                autoComplete="one-time-code"
                // Appears in direct response to submitting login credentials
                // (not on initial page load, which is the rule's real
                // concern) — focusing the code field so the user can type
                // immediately is standard, expected MFA UX
                // (jsx-a11y/no-autofocus disabled for this file in
                // eslint.config.js).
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
            <img src={LOGO_SRC} alt="Art Garage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
            <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
              Art <span className="text-primary">Garage</span>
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
                {emailDown && <EmailUnavailableNotice />}
                {forgotError && !emailDown && (
                  <p data-testid="forgot-error" className="mb-4 font-nunito text-sm font-semibold text-destructive">{forgotError}</p>
                )}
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
            <img src={LOGO_SRC} alt="Art Garage" className="h-10 w-10 rounded-xl border-2 border-border object-cover" />
            <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
              Art <span className="text-primary">Garage</span>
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
            alt="Art Garage"
            className="h-10 w-10 rounded-xl border-2 border-border object-cover"
          />
          <span className="font-fredoka text-2xl font-bold tracking-tight text-foreground">
            Art <span className="text-primary">Garage</span>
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
        {mode === "register" && emailDown && <EmailUnavailableNotice />}

        <form onSubmit={submit} className="flex flex-col gap-4">
          {mode === "register" && (
            <input
              data-testid="input-name"
              className="input-cozy"
              placeholder="Driver name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={60}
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
                I'm 18 or older and I agree to the{" "}
                <button
                  type="button"
                  data-testid="open-terms-modal"
                  onClick={() => setLegalDoc("terms")}
                  className="font-semibold text-primary underline"
                >
                  Terms of Service
                </button>{" "}
                and{" "}
                <button
                  type="button"
                  data-testid="open-privacy-modal"
                  onClick={() => setLegalDoc("privacy")}
                  className="font-semibold text-primary underline"
                >
                  Privacy Policy
                </button>.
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

        <Link
          to="/home"
          data-testid="back-to-browsing"
          className="mt-6 block text-center font-nunito text-sm text-muted-foreground transition-colors hover:text-foreground"
        >
          ← Back to browsing
        </Link>
      </div>
      <LegalModal doc={legalDoc} onOpenChange={() => setLegalDoc(null)} />
    </div>
  );
}
