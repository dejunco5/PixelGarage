import { Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

// Persistent nudge shown while exploring in demo (guest) mode.
export default function DemoBanner() {
  const { user, logout } = useAuth();
  if (!user?.is_guest) return null;

  const signUp = async () => {
    // Flag intent before logout; ProtectedRoute redirects to /login on auth clear,
    // and AuthPage reads this to open in Register mode.
    localStorage.setItem("pg-signup-intent", "1");
    await logout();
  };

  return (
    <div
      data-testid="demo-banner"
      className="flex flex-col items-center gap-2 border-b-2 border-primary/30 bg-primary/10 px-4 py-2.5 text-center sm:flex-row sm:justify-center sm:gap-3"
    >
      <span className="flex items-start justify-center gap-1.5 font-nunito text-sm leading-snug text-foreground sm:items-center">
        <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-primary sm:mt-0" />
        <span>
          You're exploring in <strong className="font-bold">Demo Mode</strong> — sign up to scan cars,
          save routes &amp; earn badges.
        </span>
      </span>
      <button
        data-testid="demo-signup-btn"
        onClick={signUp}
        className="btn-primary-cozy shrink-0 px-4 py-1.5 text-xs"
      >
        Create free account
      </button>
    </div>
  );
}
