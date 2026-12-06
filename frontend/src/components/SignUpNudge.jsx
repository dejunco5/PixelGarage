import { Lock } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";

// Subtle, reusable "this needs a free account" nudge shown only to demo guests.
// Renders nothing for signed-in users, so it can be dropped anywhere safely.
export default function SignUpNudge({
  message,
  testid = "signup-nudge",
  cta = "Create free account",
  className = "",
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user?.is_guest) return null;

  const signUp = async () => {
    localStorage.setItem("pg-signup-intent", "1");
    await logout();
    navigate("/login?mode=register");
  };

  return (
    <div
      data-testid={testid}
      className={`flex flex-col gap-2 rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 px-4 py-3 sm:flex-row sm:items-center sm:justify-between ${className}`}
    >
      <p className="flex items-start gap-2 font-nunito text-sm leading-snug text-foreground">
        <Lock className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
        <span>{message}</span>
      </p>
      <button
        data-testid={`${testid}-btn`}
        onClick={signUp}
        className="btn-primary-cozy shrink-0 self-start px-4 py-1.5 text-xs sm:self-auto"
      >
        {cta}
      </button>
    </div>
  );
}
