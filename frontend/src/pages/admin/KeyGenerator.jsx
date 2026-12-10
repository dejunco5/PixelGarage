import { useState } from "react";
import { toast } from "sonner";
import { KeyRound, Copy, RefreshCw } from "lucide-react";

const b64url = (bytes, pad = false) => {
  const s = btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_");
  return pad ? s : s.replace(/=+$/, "");
};
const random = (n) => crypto.getRandomValues(new Uint8Array(n));

// All keys are generated in this browser only — never sent to the server.
async function generateKeys() {
  const pair = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const pub = await crypto.subtle.exportKey("raw", pair.publicKey);
  const jwk = await crypto.subtle.exportKey("jwk", pair.privateKey);
  return [
    ["SECRET_KEY", b64url(random(48))],
    ["MFA_RECOVERY_PEPPER", b64url(random(48))],
    ["BYOK_FERNET_KEY", b64url(random(32), true)],
    ["MFA_FERNET_KEY", b64url(random(32), true)],
    ["BACKUP_ENCRYPTION_KEY", b64url(random(32), true)],
    ["VAPID_PUBLIC_KEY", b64url(pub)],
    ["VAPID_PRIVATE_KEY", jwk.d],
  ];
}

export default function KeyGenerator() {
  const [keys, setKeys] = useState(null);
  const [busy, setBusy] = useState(false);
  // Hide the old set while generating so keys from two different sets can't be mixed.
  const make = async () => {
    setBusy(true);
    setKeys(null);
    try {
      setKeys(await generateKeys());
    } finally {
      setBusy(false);
    }
  };
  const copy = async (name, value) => {
    try {
      await navigator.clipboard.writeText(value);
      toast.success(`${name} copied`);
    } catch {
      const el = document.querySelector(`[data-testid="admin-key-${name}"]`);
      if (el) window.getSelection()?.selectAllChildren(el);
      toast.error("Couldn't copy automatically — the key is selected, copy it by hand");
    }
  };
  return (
    <div data-testid="admin-key-generator" className="rounded-xl border-2 border-border bg-card p-4">
      <div className="mb-1 flex items-center gap-2 text-muted-foreground">
        <KeyRound className="h-4 w-4" />
        <span className="font-fredoka text-sm font-semibold">Key generator</span>
      </div>
      <p className="mb-3 font-nunito text-xs text-muted-foreground">
        Creates fresh security keys in this browser only — they are never sent anywhere. Copy each one into the
        matching key's <strong>live</strong> value in Emergent's Secrets screen. Nothing is saved here.
      </p>
      <button data-testid="admin-key-generator-btn" onClick={make} disabled={busy} className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-xs disabled:opacity-60">
        <RefreshCw className="h-3.5 w-3.5" /> {keys ? "Generate new set" : "Generate keys"}
      </button>
      {keys && (
        <ul className="mt-3 space-y-2">
          {keys.map(([name, value]) => (
            <li key={name} className="flex items-center gap-2">
              <span className="w-48 shrink-0 font-mono text-[11px] font-semibold text-foreground">{name}</span>
              <code data-testid={`admin-key-${name}`} className="min-w-0 flex-1 select-all break-all rounded bg-muted px-2 py-1 font-mono text-[11px]">{value}</code>
              <button data-testid={`admin-key-copy-${name}`} onClick={() => copy(name, value)} className="btn-ghost-cozy p-1.5" aria-label={`Copy ${name}`}>
                <Copy className="h-3.5 w-3.5" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
