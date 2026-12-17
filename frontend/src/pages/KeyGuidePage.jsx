import { useLocation, useNavigate } from "react-router-dom";
import { SectionHeading } from "@/components/SectionHeading";
import { BookKey, ExternalLink, ArrowRight, ArrowLeft, Info } from "lucide-react";
import { replayTour } from "@/lib/tours";
import PageHeader from "@/components/PageHeader";
import { SignInArt, CreateKeyArt, BillingArt, CopyKeyArt, PasteArt } from "@/components/keyguide/StepArt";

const KEYS_LINK = "https://aistudio.google.com/api-keys";

const STEPS = [
  {
    Art: SignInArt,
    title: "Open Google AI Studio",
    body: "Go to Google AI Studio's API keys page and sign in with any Google account.",
    link: true,
  },
  {
    Art: CreateKeyArt,
    title: "Create an API key",
    body: "Click “Create API key”. If it asks for a project, pick the default one (or let it create one for you).",
  },
  {
    Art: BillingArt,
    title: "Optional: turn on billing for artworks",
    body: "A free key is enough to scan, identify and save photos of your rides. Google only draws images on paid projects, so turn on billing for the key's project if you want artworks. Each artwork costs a few cents, charged by Google, not Art Garage. Tip: set a monthly budget alert in Google's billing settings.",
    optional: true,
  },
  {
    Art: CopyKeyArt,
    title: "Copy your key",
    body: "Click the copy button next to your new key. Treat it like a password and don't share it.",
  },
  {
    Art: PasteArt,
    title: "Paste it into Art Garage",
    body: "Open Settings → AI & API, paste the key and save. We check it with Google, store it encrypted and never show it again.",
  },
];

function Step({ step, n }) {
  const { Art } = step;
  return (
    <li data-testid={`key-guide-step-${n}`} className="card-cozy grid gap-5 p-5 sm:grid-cols-[1fr_1.1fr] sm:items-center sm:p-6">
      <div>
        <div className="flex items-center gap-3">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-muted font-fredoka text-section font-bold text-primary-foreground">
            {n}
          </span>
          <SectionHeading as="h2" kicker="own-key">{step.title}</SectionHeading>
          {step.optional && (
            <span className="rounded-full bg-muted px-2 py-0.5 font-nunito text-fine font-bold text-muted-foreground">For artworks</span>
          )}
        </div>
        <p className="mt-3 font-nunito text-body leading-relaxed text-muted-foreground">{step.body}</p>
        {step.link && (
          <a
            data-testid="key-guide-open-studio-link"
            href={KEYS_LINK}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-3 inline-flex items-center gap-1.5 font-fredoka text-body font-semibold text-primary underline-offset-2 hover:underline"
          >
            Open Google AI Studio <ExternalLink className="icon-sm" />
          </a>
        )}
      </div>
      <Art />
    </li>
  );
}

export default function KeyGuidePage() {
  const navigate = useNavigate();
  const tourStep = useLocation().state?.tourStep;
  const fromTour = Number.isInteger(tourStep);
  const backToTour = (testid, compact) => fromTour && (
    <button
      type="button"
      data-testid={testid}
      onClick={() => replayTour(tourStep)}
      className={`btn-ghost-cozy ${compact ? "btn-md" : "btn-lg"} whitespace-nowrap`}
    >
      <ArrowLeft className="icon-md" /> {compact ? "Back to tour" : "Back to welcome tour"}
    </button>
  );
  return (
    <div data-testid="key-guide-page" className="mx-auto max-w-4xl">
      <PageHeader
        icon={BookKey}
        title="Get Your Gemini Key"
        subtitle="Art Garage doesn't take payments. Scanning runs on your own Google Gemini key: free to create, and setup takes about two minutes."
        testid="key-guide-header"
        action={backToTour("key-guide-back-to-tour-top", true)}
      />
      <ol className="flex flex-col gap-5">
        {STEPS.map((s, i) => <Step key={s.title} step={s} n={i + 1} />)}
      </ol>
      <div className="mt-6 flex items-start gap-3 rounded-2xl border-2 border-border bg-muted/40 p-4">
        <Info className="mt-0.5 icon-lg shrink-0 text-muted-foreground" />
        <p className="font-nunito text-body text-muted-foreground">
          Without billing, your captures save the photo instead of artwork. Turn billing on any time and
          tap “I've turned on billing” on the Scan page or in Settings. Google's screens change from time to
          time, so the buttons might look a little different.
        </p>
      </div>
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <button
          data-testid="key-guide-go-settings-btn"
          onClick={() => navigate("/settings#ai-key")}
          className="btn-primary-cozy btn-md"
        >
          I have my key, add it now <ArrowRight className="icon-md" />
        </button>
        {backToTour("key-guide-back-to-tour-btn")}
      </div>
    </div>
  );
}
