// Lightweight, dependency-free password strength meter + weak-password check.
// Mirrors the server-side policy (core/passwords.py) for instant UX feedback —
// the backend remains the authoritative gate.

const COMMON = new Set([
  "password", "password1", "password123", "passw0rd", "12345678", "123456789",
  "1234567890", "123123123", "qwerty", "qwertyui", "qwertyuiop", "qwerty123",
  "letmein", "welcome", "welcome1", "iloveyou", "admin", "administrator",
  "abcd1234", "1qaz2wsx", "1q2w3e4r", "1q2w3e4r5t", "zxcvbnm", "asdfghjkl",
  "111111", "11111111", "000000", "00000000", "aaaaaaaa", "trustno1",
  "sunshine", "princess", "football", "baseball", "dragon", "monkey",
  "master", "superman", "batman", "starwars", "whatever", "changeme",
  "pixelgarage", "pixelgarage1", "artgarage", "artgarage1", "art garage", "garage123",
]);

const SEQS = ["abcdefghijklmnopqrstuvwxyz", "qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890"];

const isAllSame = (s) => s.length >= 8 && new Set(s).size === 1;

const isSequence = (s) => {
  if (s.length < 8) return false;
  for (const seq of SEQS) {
    if (seq.includes(s) || seq.split("").reverse().join("").includes(s)) return true;
  }
  let asc = true, desc = true;
  for (let i = 0; i < s.length - 1; i++) {
    if (s.charCodeAt(i + 1) !== s.charCodeAt(i) + 1) asc = false;
    if (s.charCodeAt(i + 1) !== s.charCodeAt(i) - 1) desc = false;
  }
  return asc || desc;
};

// Returns a human message if the password is too weak to accept, else null.
export function passwordWeakReason(password, { email, name } = {}) {
  const p = (password || "").normalize("NFKC").toLowerCase().trim();
  if (p.length < 8) return "Password must be at least 8 characters.";
  if (COMMON.has(p)) return "That password is too common — please choose something less guessable.";
  if (isAllSame(p)) return "That password is too repetitive — please mix it up.";
  if (isSequence(p)) return "That password is too predictable — avoid simple sequences like 12345678.";
  const tokens = [];
  if (email) {
    const e = email.normalize("NFKC").toLowerCase().trim();
    tokens.push(e, e.split("@")[0]);
  }
  if (name) {
    const dn = name.normalize("NFKC").toLowerCase().trim();
    tokens.push(dn, dn.replace(/[^a-z0-9]+/g, ""));
    dn.split(/[\s._-]+/).forEach((part) => { if (part.length >= 3) tokens.push(part); });
  }
  for (const t of tokens) {
    if (t && t.length >= 3 && p.includes(t)) return "Your password shouldn't contain your name or email.";
  }
  return null;
}

// 0 = too weak (rejected), 1 weak, 2 fair, 3 good, 4 strong
function score(password, ctx) {
  if (!password) return 0;
  if (passwordWeakReason(password, ctx)) return 0;
  let s = 0;
  if (password.length >= 8) s++;
  if (password.length >= 12) s++;
  if (/[a-z]/.test(password) && /[A-Z]/.test(password)) s++;
  if (/\d/.test(password)) s++;
  if (/[^A-Za-z0-9]/.test(password)) s++;
  return Math.min(Math.max(s - 1, 1), 4);
}

const META = [
  { label: "Too weak", color: "hsl(var(--destructive))" },
  { label: "Weak", color: "hsl(var(--warning))" },
  { label: "Fair", color: "hsl(var(--warning))" },
  { label: "Good", color: "hsl(var(--success))" },
  { label: "Strong", color: "hsl(var(--success))" },
];

export default function PasswordStrength({ password, email, name }) {
  if (!password) return null;
  const ctx = { email, name };
  const weak = passwordWeakReason(password, ctx);
  const s = score(password, ctx);
  const meta = META[s];
  return (
    <div data-testid="password-strength" className="mt-1">
      <div className="flex gap-1">
        {[0, 1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-1.5 flex-1 rounded-full transition-colors"
            style={{ backgroundColor: i < Math.max(s, 1) ? meta.color : "hsl(var(--border))" }}
          />
        ))}
      </div>
      <p
        data-testid="password-strength-label"
        className="mt-1 font-nunito text-detail font-semibold"
        style={{ color: meta.color }}
      >
        {weak ? weak : `${meta.label} password`}
      </p>
    </div>
  );
}
