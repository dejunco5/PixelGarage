import { useState } from "react";
import { BookOpen, Check, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiError } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

// Welcome-tour step: paste a Gemini key right here, or open the illustrated guide.
export default function TourKeyStep({ onOpenGuide }) {
  const { user, setUser } = useAuth();
  const [value, setValue] = useState("");
  const [busy, setBusy] = useState(false);

  const save = async (e) => {
    e.preventDefault();
    if (!value.trim() || busy) return;
    setBusy(true);
    try {
      await api.post("/profile/gemini-key", { api_key: value.trim() });
      setUser((u) => (u ? { ...u, has_gemini_key: true, scan_limit: null } : u));
      setValue("");
      toast.success("Gemini key saved, you're ready to scan!");
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail) || "Couldn't save that key.");
    } finally {
      setBusy(false);
    }
  };

  if (user?.has_gemini_key) {
    return (
      <p data-testid="welcome-tour-key-saved" className="flex items-center justify-center gap-2 rounded-xl border-2 border-primary/40 bg-primary/10 px-4 py-2.5 font-fredoka text-sm font-semibold text-foreground">
        <Check className="h-4 w-4 text-primary" /> Key saved, you're all set
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      <form onSubmit={save} className="flex gap-2">
        <input
          data-testid="welcome-tour-key-input"
          type="password"
          autoComplete="off"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="Paste your Gemini key"
          className="min-w-0 flex-1 rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-sm outline-none focus:border-primary"
        />
        <button data-testid="welcome-tour-key-save" type="submit" disabled={busy || !value.trim()} className="btn-primary-cozy flex items-center gap-1.5 px-4 py-2 text-sm disabled:opacity-60">
          {busy && <Loader2 className="h-4 w-4 animate-spin" />} Save
        </button>
      </form>
      <button
        type="button"
        data-testid="welcome-tour-key-guide"
        onClick={onOpenGuide}
        className="flex items-center justify-center gap-2 rounded-xl border-2 border-border bg-card px-4 py-2.5 font-fredoka text-sm font-semibold text-foreground transition-colors hover:border-primary"
      >
        <BookOpen className="h-4 w-4 text-primary" /> Show me how to get a free key
      </button>
    </div>
  );
}
