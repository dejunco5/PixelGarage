import { Link } from "react-router-dom";
import { KeyRound, ArrowRight } from "lucide-react";

export default function OwnKeyPrompt({ onAdd }) {
  return (
    <div data-testid="own-key-prompt" className="card-cozy flex flex-col items-start gap-4 p-6 sm:p-8">
      <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
        <KeyRound className="h-6 w-6" />
      </span>
      <div>
        <h2 className="font-fredoka text-2xl font-bold text-foreground">Bring your own Gemini key to scan</h2>
        <p className="mt-2 max-w-xl font-nunito text-sm text-muted-foreground">
          PixelGarage doesn't take payments, so scanning runs on your own Google Gemini API key. A free key
          lets you scan, identify and collect photos of your rides; pixel sprites need billing turned on in
          Google (a few cents each). Your key is encrypted and never shown again after saving.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button
          data-testid="own-key-add-btn"
          onClick={onAdd}
          className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5 text-sm"
        >
          Add my key <ArrowRight className="h-4 w-4" />
        </button>
        <Link
          data-testid="own-key-guide-link"
          to="/guide/gemini-key"
          className="font-fredoka text-sm font-semibold text-primary underline-offset-2 hover:underline"
        >
          Show me how to get a key
        </Link>
      </div>
    </div>
  );
}
