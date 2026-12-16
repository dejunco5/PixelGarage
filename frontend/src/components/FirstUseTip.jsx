import { Lightbulb, X } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import api from "@/lib/api";

// One-time, dismissible guide shown the first time a member opens a feature (remembered per account).
export default function FirstUseTip({ id, title, points, className = "" }) {
  const { user, setUser } = useAuth();
  if (!user || user.is_guest || (user.tips_seen || []).includes(id)) return null;

  const dismiss = () => {
    setUser((u) => (u ? { ...u, tips_seen: [...(u.tips_seen || []), id] } : u));
    api.post(`/auth/tips/${id}/seen`).catch(() => {});
  };

  return (
    <aside
      data-testid={`tip-${id}`}
      className={`relative rounded-2xl border-2 border-border bg-muted p-4 pr-11 text-left animate-in fade-in slide-in-from-top-2 duration-300 ${className}`}
    >
      <button
        type="button"
        data-testid={`tip-${id}-close`}
        onClick={dismiss}
        aria-label="Dismiss tip"
        className="btn-ghost-cozy btn-icon-sm absolute right-2 top-2"
      >
        <X className="icon-md" />
      </button>
      <p className="flex items-center gap-2 font-fredoka text-sub font-semibold text-foreground">
        <Lightbulb className="icon-md shrink-0 text-muted-foreground" /> {title}
      </p>
      <ul className="mt-2 grid gap-1.5 pl-6 font-nunito text-body leading-snug text-muted-foreground">
        {points.map((p) => (
          <li key={p} className="list-disc">{p}</li>
        ))}
      </ul>
      <button
        type="button"
        data-testid={`tip-${id}-got-it`}
        onClick={dismiss}
        className="btn-ghost-cozy btn-sm mt-3"
      >
        Got it
      </button>
    </aside>
  );
}
