import { useRef, useState, useEffect } from "react";
import { SectionHeading } from "@/components/SectionHeading";
import { createPortal } from "react-dom";
import FocusLayer from "@/components/FocusLayer";
import { Flag, X, Loader2 } from "lucide-react";
import api from "@/lib/api";
import { toast } from "sonner";

const REASONS = ["Spam", "Inappropriate", "Wrong info", "Offensive", "Other"];

// Reusable report/flag dialog for vehicles, routes and events.
export default function ReportDialog({ open, onClose, targetType, targetId, targetLabel }) {
  const dialogRef = useRef(null);
  const [submitting, setSubmitting] = useState(false);

  // Keyboard equivalent of the backdrop's click-to-dismiss (below) — the
  // backdrop itself is a full-screen overlay, not something a keyboard user
  // should tab to.
  useEffect(() => {
    if (!open) return undefined;
    const onKeyDown = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const submit = async (reason) => {
    setSubmitting(true);
    try {
      const { data } = await api.post("/report", { target_type: targetType, target_id: targetId, reason });
      if (data?.already_reported) toast.info("You've already reported this — we're on it.");
      else toast.success("Thanks — we'll take a look.");
      onClose();
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't submit your report. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return createPortal(
    // Click-outside-to-dismiss backdrop; Escape (above) is the keyboard
    // equivalent — an invisible full-screen overlay shouldn't be a tab stop
    // (jsx-a11y/click-events-have-key-events, no-static-element-interactions
    // disabled for this file in eslint.config.js).
    <FocusLayer focusRef={dialogRef}>
    <div
      className="pointer-events-auto fixed inset-0 z-[3000] flex items-end justify-center bg-black/50 p-0 backdrop-blur-sm sm:items-center sm:p-4"
      onClick={onClose}
      data-keep-parent-open
      data-testid="report-dialog"
    >
      {/* Stops clicks inside the dialog from bubbling to the backdrop above. */}
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-label="Report"
        data-state="open"
        tabIndex={-1}
        className="card-cozy w-full max-w-sm rounded-b-none rounded-t-2xl p-5 outline-none sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-1 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-destructive/15 text-destructive">
              <Flag className="icon-md" />
            </span>
            <SectionHeading as="h2" kicker="report">Report {targetType === "event_photo" ? "photo" : targetType}</SectionHeading>
          </div>
          <button onClick={onClose} aria-label="Close" className="btn-ghost-cozy btn-md h-8 w-8 rounded-full">
            <X className="icon-md" />
          </button>
        </div>
        {targetLabel && (
          <p className="mb-3 truncate font-nunito text-body text-muted-foreground">“{targetLabel}”</p>
        )}
        <p className="mb-3 font-nunito text-body text-muted-foreground">Why are you reporting this?</p>
        <div className="flex flex-col gap-2">
          {REASONS.map((r) => (
            <button
              key={r}
              data-testid={`report-reason-${r.toLowerCase().replace(/\s+/g, "-")}`}
              onClick={() => submit(r)}
              disabled={submitting}
              className="tap-surface flex items-center justify-between rounded-xl border-2 border-border bg-card px-4 py-2.5 text-left font-fredoka text-body font-semibold text-foreground transition-colors hover:border-destructive/60 hover:bg-destructive/10 hover:text-destructive disabled:opacity-50"
            >
              {r}
              {submitting && <Loader2 className="icon-md animate-spin" />}
            </button>
          ))}
        </div>
      </div>
    </div>
    </FocusLayer>,
    document.body
  );
}
