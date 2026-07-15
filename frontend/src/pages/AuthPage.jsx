import { useState } from "react";
import { Navigate } from "react-router-dom";
import { Gauge, Loader2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { formatApiError } from "@/lib/api";

export default function AuthPage() {
  const { user, login, register, loginWithGoogle } = useAuth();
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/scan" replace />;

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

  const inputCls =
    "w-full border border-cyan-400/25 bg-[#0b0c10] px-4 py-3 font-mono text-sm text-white outline-none transition-colors duration-150 placeholder:text-[#4A5568] focus:border-cyan-400";

  return (
    <div className="grain relative flex min-h-screen items-center justify-center bg-[#050505] px-4">
      <div className="relative z-10 w-full max-w-md">
        <div className="mb-8 flex items-center gap-2">
          <Gauge className="h-7 w-7 text-cyan-400 drop-shadow-[0_0_8px_rgba(0,255,255,0.6)]" />
          <span className="font-display text-xl font-black tracking-tighter">
            PIXEL<span className="text-cyan-400">GARAGE</span>
          </span>
        </div>

        <p className="mb-2 font-mono text-xs uppercase tracking-[0.3em]" style={{ color: "#ff00ff" }}>
          // {mode === "login" ? "access your garage" : "create your profile"}
        </p>
        <h1 className="mb-8 font-display text-3xl font-black tracking-tighter sm:text-4xl">
          {mode === "login" ? "WELCOME BACK" : "START COLLECTING"}
        </h1>

        <div className="mb-6 flex gap-3">
          {["login", "register"].map((m) => (
            <button
              key={m}
              data-testid={`tab-${m}`}
              onClick={() => {
                setMode(m);
                setError("");
              }}
              className={`px-4 py-2 font-mono text-xs uppercase tracking-[0.15em] border transition-colors duration-150 ${
                mode === m
                  ? "border-cyan-400 bg-cyan-400 text-black"
                  : "border-cyan-400/30 text-cyan-400 hover:border-cyan-400"
              }`}
            >
              {m === "login" ? "Sign In" : "Register"}
            </button>
          ))}
        </div>

        <form onSubmit={submit} className="flex flex-col gap-4">
          {mode === "register" && (
            <input
              data-testid="input-name"
              className={inputCls}
              placeholder="DRIVER NAME"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          )}
          <input
            data-testid="input-email"
            type="email"
            className={inputCls}
            placeholder="EMAIL"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <input
            data-testid="input-password"
            type="password"
            className={inputCls}
            placeholder="PASSWORD"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />

          {error && (
            <p data-testid="auth-error" className="font-mono text-xs text-[#FF3333]">
              {error}
            </p>
          )}

          <button
            data-testid="auth-submit"
            type="submit"
            disabled={busy}
            className="flex items-center justify-center gap-2 border border-cyan-400 bg-cyan-400 px-6 py-3 font-mono text-xs font-bold uppercase tracking-[0.15em] text-black transition-transform duration-100 hover:scale-[1.02] disabled:opacity-50"
          >
            {busy && <Loader2 className="h-4 w-4 animate-spin" />}
            {mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>

        <div className="my-6 flex items-center gap-3">
          <div className="h-px flex-1 bg-cyan-400/15" />
          <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-[#4A5568]">
            or
          </span>
          <div className="h-px flex-1 bg-cyan-400/15" />
        </div>

        <button
          data-testid="google-login-btn"
          onClick={loginWithGoogle}
          className="flex w-full items-center justify-center gap-3 border border-white/20 bg-white px-6 py-3 font-mono text-xs font-bold uppercase tracking-[0.12em] text-black transition-transform duration-100 hover:scale-[1.02]"
        >
          <svg className="h-4 w-4" viewBox="0 0 24 24">
            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.27-4.74 3.27-8.1z" />
            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z" />
            <path fill="#FBBC05" d="M5.84 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.18a11 11 0 0 0 0 9.88l3.66-2.84z" />
            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84C6.71 7.3 9.14 5.38 12 5.38z" />
          </svg>
          Continue with Google
        </button>
      </div>
    </div>
  );
}
