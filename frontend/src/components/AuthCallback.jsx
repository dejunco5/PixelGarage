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
        setUser(data);
        navigate("/scan", { replace: true });
      })
      .catch(() => {
        setUser(false);
        navigate("/login", { replace: true });
      });
  }, [navigate, setUser]);

  return (
    <div className="grain flex min-h-screen flex-col items-center justify-center gap-4 bg-[#050505]">
      <Loader2 className="h-8 w-8 animate-spin text-cyan-400" />
      <p className="font-mono text-xs uppercase tracking-[0.3em] text-cyan-400">
        Authenticating<span className="blink">_</span>
      </p>
    </div>
  );
}
