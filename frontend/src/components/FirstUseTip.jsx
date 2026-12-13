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
      className={`relative rounded-2xl border-2 border-primary/40 bg-primary/5 p-4 pr-11 text-left animate-in fade-in slide-in-from-top-2 duration-300 ${className}`}
    >
      <button
        type="button"
        data-testid={`tip-${id}-close`}
        onClick={dismiss}
        aria-label="Dismiss tip"
        className="absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-full text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
      >
        <X className="h-4 w-4" />
      </button>
      <p className="flex items-center gap-2 font-fredoka text-base font-semibold text-foreground">
        <Lightbulb className="h-4 w-4 shrink-0 text-primary" /> {title}
      </p>
      <ul className="mt-2 grid gap-1.5 pl-6 font-nunito text-sm leading-snug text-muted-foreground">
        {points.map((p) => (
          <li key={p} className="list-disc">{p}</li>
        ))}
      </ul>
      <button
        type="button"
        data-testid={`tip-${id}-got-it`}
        onClick={dismiss}
        className="btn-ghost-cozy mt-3 px-4 py-1.5 text-xs"
      >
        Got it
      </button>
    </aside>
  );
}
