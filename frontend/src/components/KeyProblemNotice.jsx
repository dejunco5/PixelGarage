import { Link } from "react-router-dom";
import { KeyRound } from "lucide-react";

// Shown when the user's own Gemini key stopped a sprite from being drawn (rejected or out of quota).
export default function KeyProblemNotice({ message, testid = "key-problem-notice" }) {
  return (
    <div data-testid={testid} className="mt-4 flex items-start gap-3 rounded-2xl border-2 border-destructive/40 bg-destructive/10 p-4 text-left">
      <KeyRound className="mt-0.5 icon-md shrink-0 text-destructive" />
      <div>
        <p className="font-fredoka text-body font-semibold text-foreground">Your photo is saved, but no artwork this time</p>
        <p className="mt-1 font-nunito text-body text-muted-foreground">{message || "Google didn't accept your Gemini key for drawing."}</p>
        <Link to="/settings#ai-key" data-testid={`${testid}-update`} className="mt-2 inline-block font-fredoka text-body font-semibold text-primary hover:opacity-70">
          Update my key
        </Link>
      </div>
    </div>
  );
}
