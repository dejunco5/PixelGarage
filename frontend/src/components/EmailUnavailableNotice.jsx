import { MailWarning } from "lucide-react";

export default function EmailUnavailableNotice() {
  return (
    <div
      data-testid="email-unavailable-notice"
      role="alert"
      className="mb-4 flex items-start gap-3 rounded-xl border-2 border-destructive/40 bg-destructive/10 px-4 py-3 text-left"
    >
      <MailWarning className="mt-0.5 h-5 w-5 shrink-0 text-destructive" />
      <p className="font-nunito text-sm text-foreground">
        <span className="font-bold">Email is temporarily unavailable.</span>{" "}
        We can't send confirmation or password-reset links right now, so new sign-ups and resets
        won't work yet. Please try again later or contact{" "}
        <a href="mailto:info@pixelgarage.net" className="font-semibold text-primary underline-offset-2 hover:underline">
          info@pixelgarage.net
        </a>.
      </p>
    </div>
  );
}
