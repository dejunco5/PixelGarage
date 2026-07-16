import { useNavigate } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

// Persistent nudge shown while exploring in demo (guest) mode.
export default function DemoBanner() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user?.is_guest) return null;

  const signUp = async () => {
    await logout();
    navigate("/login?mode=register", { replace: true });
  };

  return (
    <div
      data-testid="demo-banner"
      className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1.5 border-b-2 border-primary/30 bg-primary/10 px-4 py-2 text-center"
    >
      <span className="flex items-center gap-1.5 font-nunito text-sm text-foreground">
        <Sparkles className="h-4 w-4 shrink-0 text-primary" />
        You're exploring in <strong className="font-bold">Demo Mode</strong> — sign up to scan cars, save routes &amp; earn badges.
      </span>
      <button
        data-testid="demo-signup-btn"
        onClick={signUp}
        className="btn-primary-cozy px-4 py-1.5 text-xs"
      >
        Create free account
      </button>
    </div>
  );
}
