import { Link } from "react-router-dom";
import { SectionHeading } from "@/components/SectionHeading";
import { KeyRound, ArrowRight } from "lucide-react";

export default function OwnKeyPrompt({ onAdd }) {
  return (
    <div data-testid="own-key-prompt" className="card-cozy flex flex-col items-start gap-4 p-6 sm:p-8">
      <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-muted text-foreground">
        <KeyRound className="icon-xl" />
      </span>
      <div>
        <SectionHeading as="h2" kicker="own-key">Bring Your Own Gemini Key to Scan</SectionHeading>
        <p className="mt-2 max-w-xl font-nunito text-body text-muted-foreground">
          Art Garage doesn't take payments, so scanning runs on your free Gemini key from Google (a personal access key you create once). A free key
          lets you scan, identify and collect photos of your rides; artworks need billing turned on in
          Google (a few cents each). Your key is encrypted and never shown again after saving.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button
          data-testid="own-key-add-btn"
          onClick={onAdd}
          className="btn-primary-cozy btn-md"
        >
          Add my key <ArrowRight className="icon-md" />
        </button>
        <Link
          data-testid="own-key-guide-link"
          to="/guide/gemini-key"
          className="font-fredoka text-body font-semibold text-primary underline-offset-2 hover:underline"
        >
          Show me how to get a key
        </Link>
      </div>
    </div>
  );
}
