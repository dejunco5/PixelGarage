import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2 } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

export default function AuthCallback() {
  const navigate = useNavigate();
  const { setUser } = useAuth();
  const done = useRef(false);

  useEffect(() => {
    if (done.current) return;
    done.current = true;
    const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    const sid = params.get("session_id");
    if (!sid) {
      navigate("/login", { replace: true });
      return;
    }
    api
      .post("/auth/google-session", { session_id: sid })
      .then(({ data }) => {
        if (data && data.mfa_required) {
          // Second factor required — the mfa_pending cookie is already set;
          // hand off to the login page's MFA step to collect the code.
          navigate("/login?mfa=1", { replace: true });
          return;
        }
        setUser(data);
        navigate("/home", { replace: true });
      })
      .catch(() => {
        navigate("/login", { replace: true });
      });
  }, [navigate, setUser]);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-background">
      <Loader2 className="h-8 w-8 animate-spin text-primary" />
      <p className="font-vt323 text-lg uppercase tracking-widest text-primary">
        Loading your garage…
      </p>
    </div>
  );
}
