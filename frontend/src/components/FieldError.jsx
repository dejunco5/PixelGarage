import { AlertCircle } from "lucide-react";

// Inline, persistent validation/rejection message shown directly on a form
// field (or beside a Save button) instead of a transient toast. Used for
// content-moderation rejections returned by the backend.
export function FieldError({ message, testid, className = "" }) {
  if (!message) return null;
  return (
    <p
      role="alert"
      data-testid={testid}
      className={`mt-1.5 flex items-start gap-1.5 font-nunito text-xs leading-snug text-destructive ${className}`}
    >
      <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
      <span>{message}</span>
    </p>
  );
}

export default FieldError;
