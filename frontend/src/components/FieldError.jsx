import { useEffect, useRef, useState } from "react";
import { AlertCircle, Flag, Check } from "lucide-react";
import api from "@/lib/api";

// Inline, persistent validation/rejection message shown directly on a form
// field (or beside a Save button) instead of a transient toast. When a message
// appears it scrolls itself (and the field above it) into view so it is never
// missed on long forms. If an `appeal` payload is provided, it also offers a
// one-tap "Request a review" action for members who think the rejection was a
// mistake (routes to the admin Inbox).
export function FieldError({ message, testid, className = "", appeal = null }) {
  const ref = useRef(null);
  const [sent, setSent] = useState(false);
  const [sending, setSending] = useState(false);
  const [appealErr, setAppealErr] = useState(false);

  useEffect(() => {
    if (message && ref.current) {
      ref.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    setSent(false);
    setAppealErr(false);
  }, [message]);

  if (!message) return null;

  const canAppeal = appeal && (appeal.text || "").trim();

  const submitAppeal = async () => {
    setSending(true);
    setAppealErr(false);
    try {
      await api.post("/moderation/appeal", {
        field: appeal.field,
        text: appeal.text,
        reason: message,
        context: appeal.context || "",
      });
      setSent(true);
    } catch {
      setAppealErr(true);
    } finally {
      setSending(false);
    }
  };

  return (
    <div ref={ref} className={`mt-1.5 ${className}`}>
      <p
        role="alert"
        data-testid={testid}
        className="inline-flex items-start gap-1.5 font-nunito text-xs leading-snug text-destructive"
      >
        <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        <span>{message}</span>
      </p>
      {canAppeal &&
        (sent ? (
          <p
            data-testid={testid ? `${testid}-appeal-sent` : undefined}
            className="mt-1 flex items-center justify-center gap-1 font-nunito text-[11px] text-muted-foreground"
          >
            <Check className="h-3 w-3" /> Thanks — sent for review.
          </p>
        ) : (
          <button
            type="button"
            onClick={submitAppeal}
            disabled={sending}
            data-testid={testid ? `${testid}-appeal` : undefined}
            className="mt-1 inline-flex items-center gap-1 font-nunito text-[11px] font-semibold text-muted-foreground underline underline-offset-2 transition-colors hover:text-foreground disabled:opacity-60"
          >
            <Flag className="h-3 w-3" /> Think this is a mistake? Request a review
          </button>
        ))}
      {canAppeal && appealErr && !sent && (
        <p data-testid={testid ? `${testid}-appeal-error` : undefined} className="mt-1 font-nunito text-[11px] text-destructive">
          Couldn&apos;t send your review request. Please try again.
        </p>
      )}
    </div>
  );
}

export default FieldError;
