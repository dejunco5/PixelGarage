import { useState } from "react";
import { Star, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { INFO_ACTION_CLASS } from "@/components/InfoBlocks";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";

// The one Interested toggle (event info page design, used on cards too): ghost action button, primary star that
// fills when you're interested. The button itself never fills, so the filled star always sits on the card surface.
// `inCard` renders a span with role="button" because event cards are themselves buttons.
export default function InterestedButton({ event, onChange, testid, inCard = false }) {
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const [busy, setBusy] = useState(false);
  const on = Boolean(event.is_interested);

  const toggle = async (e) => {
    e?.stopPropagation();
    if (busy) return;
    if (!user || user.is_guest) return promptSignup("Create a free account to save events you're interested in.");
    setBusy(true);
    try {
      const { data } = await api.post(`/events/${event.id}/interested`);
      onChange?.({ is_interested: data.is_interested, interested_count: data.interested_count });
    } catch {
      toast.error("Couldn't update. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const body = (
    <>
      {busy ? <Loader2 className="icon-md animate-spin text-primary" /> : <Star className={`icon-md text-primary ${on ? "fill-current" : ""}`} />}
      {on ? "Interested" : "Interested?"}
    </>
  );
  const common = { "data-testid": testid, "aria-pressed": on, className: INFO_ACTION_CLASS };
  if (inCard) {
    return (
      <span role="button" tabIndex={0} aria-disabled={busy} {...common} onClick={toggle}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(e); } }}>
        {body}
      </span>
    );
  }
  return <button type="button" {...common} onClick={toggle} disabled={busy}>{body}</button>;
}
