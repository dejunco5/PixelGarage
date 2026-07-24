import { useState, useEffect } from "react";
import { Navigate, useSearchParams } from "react-router-dom";
import { Loader2, PlayCircle } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { formatApiError } from "@/lib/api";
import { LOGO_SRC } from "@/lib/appEnv";

export default function AuthPage() {
  const { user, login, register, loginWithGoogle, startDemo } = useAuth();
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
  const [demoBusy, setDemoBusy] = useState(false);

  if (user && !user.is_guest) return <Navigate to="/home" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(name, email, password);
    } catch (err) {
      setError(formatApiError(err.response?.data?.detail) || err.message);
    } finally {
      setBusy(false);
    }
  };

  const exploreDemo = async () => {
    setError("");
    setDemoBusy(true);
    try {
      await startDemo();
    } catch (err) {
      setError(formatApiError(err.response?.data?.detail) || err.message);
      setDemoBusy(false);
    }
  };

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
          onClick={loginWithGoogle}
          className="btn-ghost-cozy flex w-full items-center justify-center gap-3 px-6 py-3.5 text-base"
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24">
            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.27-4.74 3.27-8.1z" />
            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z" />
            <path fill="#FBBC05" d="M5.84 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.18a11 11 0 0 0 0 9.88l3.66-2.84z" />
            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84C6.71 7.3 9.14 5.38 12 5.38z" />
          </svg>
          Continue with Google
        </button>

        <button
          data-testid="demo-mode-btn"
          onClick={exploreDemo}
          disabled={demoBusy}
          className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl border-2 border-dashed border-primary/50 px-6 py-3 font-fredoka text-sm font-semibold text-primary transition-colors hover:bg-primary/10 disabled:opacity-60"
        >
          {demoBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <PlayCircle className="h-4 w-4" />}
          Explore the demo — no sign-up needed
        </button>
        <p className="mt-2 text-center font-nunito text-xs text-muted-foreground">
          Browse the live community feed, map &amp; routes. Read-only preview.
        </p>
      </div>
    </div>
  );
}
