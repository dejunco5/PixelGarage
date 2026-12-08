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

// Remembers the full last-picked background (any mode) so the regenerate drawer
// can default to it.
const LAST_KEY = "pg-bg-last";
export const getLastBackground = () => {
  try {
    const v = JSON.parse(localStorage.getItem(LAST_KEY));
    return v && typeof v === "object" ? v : null;
  } catch {
    return null;
  }
};
export function setLastBackground(bg) {
  if (!bg) return;
  try {
    localStorage.setItem(LAST_KEY, JSON.stringify(bg));
  } catch {
    /* ignore */
  }
}

// Remembers the last-chosen art style so the next scan + the regenerate drawer
// default to it.
const LAST_STYLE_KEY = "pg-art-style-last";
export const getLastStyle = () => {
  try {
    return localStorage.getItem(LAST_STYLE_KEY) || "pixel_art";
  } catch {
    return "pixel_art";
  }
};
export function setLastStyle(style) {
  if (!style) return;
  try {
    localStorage.setItem(LAST_STYLE_KEY, style);
  } catch {
    /* ignore */
  }
}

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
