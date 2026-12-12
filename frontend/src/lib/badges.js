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

// A cheerful two-sided confetti burst, respecting the reduced-motion preference.
export function celebrate(colors) {
  if (document.documentElement.classList.contains("reduce-motion")) return;
  const opts = { spread: 70, startVelocity: 45, ticks: 200, zIndex: 9999, ...(colors ? { colors } : {}) };
  confetti({ ...opts, particleCount: 80, origin: { x: 0.2, y: 0.7 }, angle: 60 });
  confetti({ ...opts, particleCount: 80, origin: { x: 0.8, y: 0.7 }, angle: 120 });
}

// A bigger, multi-stage burst for special milestones (e.g. streak milestones).
export function celebrateBig() {
  if (document.documentElement.classList.contains("reduce-motion")) return;
  const opts = { spread: 90, startVelocity: 55, ticks: 260, zIndex: 9999 };
  const fire = (x, angle) => confetti({ ...opts, particleCount: 140, origin: { x, y: 0.7 }, angle });
  fire(0.15, 55);
  fire(0.85, 125);
  setTimeout(() => { fire(0.3, 70); fire(0.7, 110); }, 220);
  setTimeout(() => confetti({ ...opts, particleCount: 120, spread: 130, origin: { x: 0.5, y: 0.4 } }), 420);
}

// Celebrate freshly-earned badges: persist a "new" cue, fire confetti, and toast.
export function announceBadges(badges) {
  if (!badges || !badges.length) return;
  addNewBadgeIds(badges.map((b) => b.id));
  celebrate();
  const names = badges.map((b) => b.name);
  const title =
    badges.length === 1
      ? `Badge unlocked: ${names[0]}!`
      : `${badges.length} badges unlocked!`;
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

