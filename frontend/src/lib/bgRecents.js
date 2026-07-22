// Remembers a user's last few picked solid colors and gradients so they can
// reuse them with one tap on the next scan. Stored locally per browser.
const COLORS_KEY = "pg-bg-recent-colors";
const GRADS_KEY = "pg-bg-recent-gradients";
const MAX = 6;

const read = (k) => {
  try {
    const v = JSON.parse(localStorage.getItem(k));
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
};
const write = (k, v) => {
  try {
    localStorage.setItem(k, JSON.stringify(v.slice(0, MAX)));
  } catch {
    /* ignore quota / private-mode errors */
  }
};

export const getRecentColors = () => read(COLORS_KEY);
export const getRecentGradients = () => read(GRADS_KEY);

export function pushRecentBackground(bg) {
  if (!bg) return;
  if (bg.mode === "color" && bg.color) {
    const list = read(COLORS_KEY).filter((c) => c.toLowerCase() !== bg.color.toLowerCase());
    write(COLORS_KEY, [bg.color, ...list]);
  } else if (bg.mode === "gradient" && bg.color_top && bg.color_bottom) {
    const item = { top: bg.color_top, bottom: bg.color_bottom };
    const key = (g) => `${g.top}|${g.bottom}`.toLowerCase();
    const list = read(GRADS_KEY).filter((g) => key(g) !== key(item));
    write(GRADS_KEY, [item, ...list]);
  }
}
