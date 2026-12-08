import { Copy, KeyRound, Plus, CreditCard, Check } from "lucide-react";
import BrowserFrame, { Tap } from "./BrowserFrame";

const KEYS_URL = "aistudio.google.com/api-keys";

export function SignInArt() {
  return (
    <BrowserFrame url={KEYS_URL} testid="guide-art-signin">
      <div className="flex flex-col items-center gap-3 py-2 text-center">
        <span className="font-fredoka text-lg font-bold text-foreground">Google AI Studio</span>
        <span className="font-nunito text-xs text-muted-foreground">Sign in with your Google account</span>
        <span className="relative rounded-full border-2 border-border bg-background px-4 py-1.5 font-nunito text-xs font-semibold text-foreground">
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
        <span className="font-fredoka text-base font-bold text-foreground">API keys</span>
        <span className="relative flex items-center gap-1 rounded-full bg-primary px-3 py-1.5 font-nunito text-xs font-bold text-primary-foreground">
          <Plus className="h-3.5 w-3.5" /> Create API key
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
      <div className="mt-4 space-y-2">
        <div className="h-3 w-3/4 rounded bg-muted" />
        <div className="h-3 w-1/2 rounded bg-muted" />
        <div className="mt-3 rounded-lg border-2 border-dashed border-border px-3 py-2 font-nunito text-[11px] text-muted-foreground">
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
        <span className="flex items-center gap-2 font-nunito text-xs text-foreground">
          <KeyRound className="h-4 w-4 text-primary" /> Default Gemini Project
        </span>
        <span className="rounded-md bg-muted px-2 py-0.5 font-nunito text-[10px] font-semibold text-muted-foreground">Free tier</span>
      </div>
      <div className="mt-4 flex justify-end">
        <span className="relative flex items-center gap-1 rounded-full border-2 border-primary px-3 py-1.5 font-nunito text-xs font-bold text-primary">
          <CreditCard className="h-3.5 w-3.5" /> Set up billing
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
    </BrowserFrame>
  );
}

export function CopyKeyArt() {
  return (
    <BrowserFrame url={KEYS_URL} testid="guide-art-copy">
      <span className="font-nunito text-xs text-muted-foreground">Your new key</span>
      <div className="mt-2 flex items-center gap-2 rounded-xl border-2 border-border bg-background px-3 py-2">
        <span className="flex-1 truncate font-mono text-xs text-foreground">AIzaSy••••••••••••••••••••••Xk4</span>
        <span className="relative rounded-md bg-primary/15 p-1.5 text-primary">
          <Copy className="h-4 w-4" />
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
      <p className="mt-3 font-nunito text-[11px] text-muted-foreground">Keys usually start with “AIza”.</p>
    </BrowserFrame>
  );
}

export function PasteArt() {
  return (
    <BrowserFrame url="pixelgarage.net/settings" testid="guide-art-paste">
      <span className="font-vt323 text-[14px] uppercase tracking-widest text-secondary">AI &amp; API</span>
      <div className="mt-2 rounded-xl border-2 border-border bg-background px-3 py-2 font-mono text-xs text-muted-foreground">
        Paste your Gemini API key
      </div>
      <div className="mt-3 flex justify-end">
        <span className="relative flex items-center gap-1 rounded-xl bg-primary px-3 py-1.5 font-fredoka text-xs font-bold text-primary-foreground">
          <Check className="h-3.5 w-3.5" /> Save key
          <Tap className="-right-3 -top-3" />
        </span>
      </div>
    </BrowserFrame>
  );
}
