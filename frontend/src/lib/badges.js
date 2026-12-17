import confetti from "canvas-confetti";
import { toast } from "sonner";
import { refreshNotifications } from "@/lib/notifications";
import { playSfx } from "@/lib/sfx";

const KEY = "pg-new-badges";

// Canonical badge tier colors — single source of truth (used by BadgeCard,
// public profile, and anywhere badges render).
export const TIER_COLOR = {
  bronze: "#c1793f",
  silver: "#9aa4ad",
  gold: "#e0a92b",
  platinum: "#3aa6a0",
  diamond: "#8b7fe8",
};

export const tierColor = (tier) => TIER_COLOR[tier] || TIER_COLOR.bronze;
// Display name for a stored tier ("gold" -> "Gold"); stored values stay lowercase.
export const tierLabel = (tier) => (tier ? tier[0].toUpperCase() + tier.slice(1) : "");

export function getNewBadgeIds() {
  try {
    const raw = localStorage.getItem(KEY);
    const arr = raw ? JSON.parse(raw) : [];
    return Array.isArray(arr) ? arr : [];
  } catch {
    return [];
  }
}

export function addNewBadgeIds(ids) {
  if (!ids || !ids.length) return;
  try {
    const merged = Array.from(new Set([...getNewBadgeIds(), ...ids]));
    localStorage.setItem(KEY, JSON.stringify(merged));
  } catch {
    /* ignore */
  }
}

export function clearNewBadgeIds() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}

// Celebration burst (Phase 18): theme-accent confetti, at most 1.5s, never blocks input. Calls that land
// together (badge + level-up + quest/streak) merge into one burst; reduced motion gets a static accent highlight.
const BURST_MS = 1500;
let pending = null;

function accentHex(lightnessShift = 0) {
  const [h, s, l] = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim().split(/\s+/).map(parseFloat);
  const L = Math.min(95, Math.max(5, l + lightnessShift)) / 100, S = s / 100;
  const f = (n) => { const k = (n + h / 30) % 12; const c = L - S * Math.min(L, 1 - L) * Math.max(-1, Math.min(k - 3, 9 - k, 1));
    return Math.round(255 * c).toString(16).padStart(2, "0"); };
  return `#${f(0)}${f(8)}${f(4)}`;
}

function reducedMotion() {
  return document.documentElement.classList.contains("reduce-motion") || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

function fire({ big, colors }) {
  if (reducedMotion()) {  // static highlight: an accent frame, no animation
    const el = document.createElement("div");
    el.setAttribute("data-testid", "celebration-highlight");
    el.setAttribute("aria-hidden", "true");
    el.style.cssText = "position:fixed;inset:0;pointer-events:none;z-index:9999;box-shadow:inset 0 0 0 6px hsl(var(--accent));";
    document.body.appendChild(el);
    setTimeout(() => el.remove(), BURST_MS);
    return;
  }
  const opts = { spread: big ? 90 : 70, startVelocity: big ? 50 : 42, ticks: 75, gravity: 1.3, zIndex: 9999,
    colors: colors || [accentHex(0), accentHex(12), accentHex(-12)], disableForReducedMotion: true };
  confetti({ ...opts, particleCount: big ? 120 : 80, origin: { x: 0.2, y: 0.7 }, angle: 60 });
  confetti({ ...opts, particleCount: big ? 120 : 80, origin: { x: 0.8, y: 0.7 }, angle: 120 });
  if (big) setTimeout(() => confetti({ ...opts, particleCount: 100, spread: 120, origin: { x: 0.5, y: 0.45 } }), 200);
}

// One burst per moment: anything that calls within 150ms joins the same celebration.
export function celebrate(colors, big = false) {
  if (pending) {
    pending.big = pending.big || big;
    if (!colors) pending.colors = null;  // an accent celebration wins over a rarity-coloured one
    return;
  }
  pending = { colors: colors || null, big };
  setTimeout(() => { const p = pending; pending = null; fire(p); }, 150);
}

export function celebrateBig() {
  celebrate(null, true);
}

// Celebrate freshly-earned badges: persist a "new" cue, fire confetti, and toast.
export function announceBadges(badges) {
  if (!badges || !badges.length) return;
  addNewBadgeIds(badges.map((b) => b.id));
  celebrate();
  const names = badges.map((b) => b.name);
  const title =
    badges.length === 1
      ? `Badge Unlocked: ${names[0]}!`
      : `${badges.length} Badges Unlocked!`;
  toast.success(title, {
    description: badges.length === 1 ? badges[0].description : names.join(" · "),
    duration: 6000,
  });
  refreshNotifications();
}

// Celebrate a level-up: confetti + a distinct toast.
export function announceLevelUp(levelUp) {
  if (!levelUp) return;
  celebrate();
  playSfx("levelup");
  toast.success(`Level ${levelUp.level} reached!`, {
    description: `You're now a ${levelUp.title}. Keep it rolling!`,
    duration: 6000,
  });
  refreshNotifications();
}

