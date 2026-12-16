import { Info } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";

// Persistent nudge shown while browsing as a guest / anonymous visitor.
export default function DemoBanner() {
  const { user } = useAuth();
  const navigate = useNavigate();
  if (!user?.is_guest) return null;

  const signUp = () => navigate("/login?mode=register");

  return (
    <div
      data-testid="demo-banner"
      className="flex items-center justify-center gap-2 border-b-2 border-border bg-muted px-3 py-2 text-center sm:gap-3 sm:px-4 sm:py-2.5"
    >
      <span className="flex min-w-0 items-center justify-center gap-1.5 font-nunito text-detail leading-snug text-foreground sm:text-body">
        <Info className="icon-md shrink-0 text-muted-foreground" />
        <span className="truncate">
          <span className="sm:hidden">
            <strong className="font-bold">Demo Mode</strong> — sign up to save progress
          </span>
          <span className="hidden sm:inline">
            You're exploring in <strong className="font-bold">Demo Mode</strong> — sign up to scan cars,
            save routes &amp; earn badges.
          </span>
        </span>
      </span>
      <button
        data-testid="demo-signup-btn"
        onClick={signUp}
        className="btn-primary-cozy btn-sm shrink-0 sm:px-4"
      >
        <span className="sm:hidden">Sign up</span>
        <span className="hidden sm:inline">Create free account</span>
      </button>
    </div>
  );
}
