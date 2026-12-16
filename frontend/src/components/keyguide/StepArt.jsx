import { Copy, KeyRound, Plus, CreditCard, Check } from "lucide-react";
import BrowserFrame, { Tap } from "./BrowserFrame";

const KEYS_URL = "aistudio.google.com/api-keys";

export function SignInArt() {
  return (
    <BrowserFrame url={KEYS_URL} testid="guide-art-signin">
      <div className="flex flex-col items-center gap-3 py-2 text-center">
        <span className="font-fredoka text-section font-bold text-foreground">Google AI Studio</span>
        <span className="font-nunito text-detail text-muted-foreground">Sign in with your Google account</span>
        <span className="relative rounded-full border-2 border-border bg-background px-4 py-1.5 font-nunito text-detail font-semibold text-foreground">
          G&nbsp;&nbsp;Continue with Google
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
    </BrowserFrame>
  );
}

export function CreateKeyArt() {
  return (
    <BrowserFrame url={KEYS_URL} testid="guide-art-create">
      <div className="flex items-center justify-between">
        <span className="font-fredoka text-sub font-bold text-foreground">API keys</span>
        <span className="relative flex items-center gap-1 rounded-full bg-muted px-3 py-1.5 font-nunito text-detail font-bold text-primary-foreground">
          <Plus className="icon-sm" /> Create API key
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
      <div className="mt-4 space-y-2">
        <div className="h-3 w-3/4 rounded bg-muted" />
        <div className="h-3 w-1/2 rounded bg-muted" />
        <div className="mt-3 rounded-lg border-2 border-dashed border-border px-3 py-2 font-nunito text-fine text-muted-foreground">
          Choose a project → <span className="font-semibold text-foreground">Default Gemini Project</span>
        </div>
      </div>
    </BrowserFrame>
  );
}

export function BillingArt() {
  return (
    <BrowserFrame url={KEYS_URL} testid="guide-art-billing">
      <div className="flex items-center justify-between rounded-xl border-2 border-border bg-background px-3 py-2">
        <span className="flex items-center gap-2 font-nunito text-detail text-foreground">
          <KeyRound className="icon-md text-muted-foreground" /> Default Gemini Project
        </span>
        <span className="rounded-md bg-muted px-2 py-0.5 font-nunito text-fine font-semibold text-muted-foreground">Free tier</span>
      </div>
      <div className="mt-4 flex justify-end">
        <span className="relative flex items-center gap-1 rounded-full border-2 border-border px-3 py-1.5 font-nunito text-detail font-bold text-foreground">
          <CreditCard className="icon-sm" /> Set up billing
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
    </BrowserFrame>
  );
}

export function CopyKeyArt() {
  return (
    <BrowserFrame url={KEYS_URL} testid="guide-art-copy">
      <span className="font-nunito text-detail text-muted-foreground">Your new key</span>
      <div className="mt-2 flex items-center gap-2 rounded-xl border-2 border-border bg-background px-3 py-2">
        <span className="flex-1 truncate font-data text-detail text-foreground">AIzaSy••••••••••••••••••••••Xk4</span>
        <span className="relative rounded-md bg-muted p-1.5 text-foreground">
          <Copy className="icon-md" />
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
      <p className="mt-3 font-nunito text-fine text-muted-foreground">Keys usually start with “AIza”.</p>
    </BrowserFrame>
  );
}

export function PasteArt() {
  return (
    <BrowserFrame url="artgarage.app/settings" testid="guide-art-paste">
      <span className="font-data text-body text-muted-foreground">AI &amp; API</span>
      <div className="mt-2 rounded-xl border-2 border-border bg-background px-3 py-2 font-data text-detail text-muted-foreground">
        Paste your Gemini API key
      </div>
      <div className="mt-3 flex justify-end">
        <span className="relative flex items-center gap-1 rounded-xl bg-muted px-3 py-1.5 font-fredoka text-detail font-bold text-primary-foreground">
          <Check className="icon-sm" /> Save key
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
    </BrowserFrame>
  );
}
