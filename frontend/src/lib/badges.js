import confetti from "canvas-confetti";
import { toast } from "sonner";

const KEY = "pg-new-badges";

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
export function celebrate() {
  if (document.documentElement.classList.contains("reduce-motion")) return;
  const opts = { spread: 70, startVelocity: 45, ticks: 200, zIndex: 9999 };
  confetti({ ...opts, particleCount: 80, origin: { x: 0.2, y: 0.7 }, angle: 60 });
  confetti({ ...opts, particleCount: 80, origin: { x: 0.8, y: 0.7 }, angle: 120 });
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
}
