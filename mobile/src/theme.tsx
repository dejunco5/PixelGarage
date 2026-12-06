// PixelGarage design tokens + theme engine. Mirrors the web's theme registry
// (/app/frontend/src/lib/themes.js + index.css). A theme's swatch (bg/primary/
// accent + mode) drives a full derived palette so members can personalise the
// app, including unlockable "secret" themes. Warm, playful, retro-game feel.

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { StyleSheet } from "react-native";
import { storage } from "@/src/utils/storage";
import { api } from "@/src/api/client";

export type ColorScheme = "light" | "dark";
const THEME_KEY = "pg_theme_id";

// ---------- HSL helpers (swatches are "hsl(H S% L%)") ----------
function parseHsl(str: string): { h: number; s: number; l: number } {
  const m = str.match(/hsl\(\s*([\d.]+)\s+([\d.]+)%\s+([\d.]+)%\s*\)/i);
  if (!m) return { h: 0, s: 0, l: 50 };
  return { h: +m[1], s: +m[2], l: +m[3] };
}
function css(h: number, s: number, l: number): string {
  return `hsl(${Math.round(h)}, ${Math.round(Math.max(0, Math.min(100, s)))}%, ${Math.round(Math.max(0, Math.min(100, l)))}%)`;
}
function shiftL(str: string, dl: number, ds = 0): string {
  const { h, s, l } = parseHsl(str);
  return css(h, s + ds, l + dl);
}
function onColor(str: string): string {
  const { l } = parseHsl(str);
  return l >= 62 ? "#1C1714" : "#FFFFFF";
}

// ---------- Base palettes (used as the derivation foundation) ----------
const lightBase = {
  surface: "#FCFBF8", onSurface: "#2C2321", surfaceSecondary: "#FFFFFF", onSurfaceSecondary: "#2C2321",
  surfaceTertiary: "#F5F1EB", onSurfaceTertiary: "#70605C", surfaceInverse: "#2C2321", onSurfaceInverse: "#FCFBF8", muted: "#70605C",
  brand: "#E17C60", onBrand: "#FFFFFF", brandPrimary: "#E17C60", onBrandPrimary: "#FFFFFF",
  brandSecondary: "#7FB89C", onBrandSecondary: "#1E2B23", brandTertiary: "#F6CE8C", onBrandTertiary: "#2C2321",
  accent: "#F6CE8C", onAccent: "#2C2321",
  success: "#15803D", onSuccess: "#FFFFFF", warning: "#B45309", onWarning: "#FFFFFF", error: "#DF3A3A", onError: "#FFFFFF", info: "#1D4ED8", onInfo: "#FFFFFF",
  border: "#DAD0C8", borderStrong: "#C9BBB0", divider: "#E6DED5",
};
const darkBase: typeof lightBase = {
  surface: "#1F1A24", onSurface: "#FCFBF8", surfaceSecondary: "#2C2230", onSurfaceSecondary: "#FCFBF8",
  surfaceTertiary: "#39343F", onSurfaceTertiary: "#C4BBA8", surfaceInverse: "#FCFBF8", onSurfaceInverse: "#1F1A24", muted: "#C4BBA8",
  brand: "#F4A362", onBrand: "#1F1A24", brandPrimary: "#F4A362", onBrandPrimary: "#1F1A24",
  brandSecondary: "#36BBA9", onBrandSecondary: "#06201C", brandTertiary: "#EBC46A", onBrandTertiary: "#1F1A24",
  accent: "#EBC46A", onAccent: "#1F1A24",
  success: "#4ADE80", onSuccess: "#06220F", warning: "#FBBF24", onWarning: "#241803", error: "#F0695F", onError: "#2A0A08", info: "#93C5FD", onInfo: "#0A1A2E",
  border: "#4B4257", borderStrong: "#5E5468", divider: "#3A333F",
};

export type ThemeColors = typeof lightBase;

export type ThemeDef = { id: string; label: string; mode: ColorScheme; secret?: boolean; season?: boolean; swatch: { bg: string; primary: string; accent: string } };

// Mirrors web lib/themes.js (base + secret + season).
export const THEMES: ThemeDef[] = [
  { id: "sunny", label: "Sunny Day", mode: "light", swatch: { bg: "hsl(42 45% 98%)", primary: "hsl(13 68% 63%)", accent: "hsl(37 83% 75%)" } },
  { id: "mint", label: "Mint Breeze", mode: "light", swatch: { bg: "hsl(150 30% 97%)", primary: "hsl(168 55% 40%)", accent: "hsl(95 45% 68%)" } },
  { id: "coastal", label: "Coastal", mode: "light", swatch: { bg: "hsl(205 55% 97%)", primary: "hsl(205 78% 52%)", accent: "hsl(45 90% 68%)" } },
  { id: "blossom", label: "Blossom", mode: "light", swatch: { bg: "hsl(340 50% 98%)", primary: "hsl(332 62% 60%)", accent: "hsl(45 90% 78%)" } },
  { id: "paper", label: "Vintage Paper", mode: "light", swatch: { bg: "hsl(40 38% 94%)", primary: "hsl(24 52% 46%)", accent: "hsl(38 58% 62%)" } },
  { id: "midnight", label: "Night Drive", mode: "dark", swatch: { bg: "hsl(270 16% 12%)", primary: "hsl(27 87% 67%)", accent: "hsl(43 74% 66%)" } },
  { id: "deepsea", label: "Deep Sea", mode: "dark", swatch: { bg: "hsl(215 42% 9%)", primary: "hsl(195 85% 55%)", accent: "hsl(175 70% 48%)" } },
  { id: "terminal", label: "Terminal Green", mode: "dark", swatch: { bg: "hsl(150 22% 8%)", primary: "hsl(140 62% 48%)", accent: "hsl(55 78% 58%)" } },
  { id: "campfire", label: "Campfire", mode: "dark", swatch: { bg: "hsl(20 24% 10%)", primary: "hsl(25 90% 58%)", accent: "hsl(45 85% 60%)" } },
  { id: "crimson", label: "Crimson Dusk", mode: "dark", swatch: { bg: "hsl(260 22% 9%)", primary: "hsl(345 80% 60%)", accent: "hsl(320 70% 64%)" } },
  // Secret (unlockable)
  { id: "neon", label: "Neon Cruise", mode: "dark", secret: true, swatch: { bg: "hsl(258 45% 8%)", primary: "hsl(322 90% 62%)", accent: "hsl(190 95% 55%)" } },
  { id: "pitlane", label: "Pit Lane", mode: "light", secret: true, swatch: { bg: "hsl(220 10% 93%)", primary: "hsl(48 96% 47%)", accent: "hsl(355 76% 46%)" } },
  { id: "blueprint", label: "Blueprint", mode: "dark", secret: true, swatch: { bg: "hsl(214 60% 12%)", primary: "hsl(196 90% 58%)", accent: "hsl(180 70% 55%)" } },
  { id: "trailblazer", label: "Trailblazer", mode: "light", secret: true, swatch: { bg: "hsl(34 42% 93%)", primary: "hsl(18 62% 48%)", accent: "hsl(95 30% 60%)" } },
  { id: "noir", label: "Getaway Car", mode: "dark", secret: true, swatch: { bg: "hsl(0 0% 7%)", primary: "hsl(45 90% 58%)", accent: "hsl(0 0% 70%)" } },
  { id: "gameboy", label: "Retro Ride", mode: "light", secret: true, swatch: { bg: "hsl(74 38% 72%)", primary: "hsl(120 34% 26%)", accent: "hsl(96 42% 42%)" } },
  { id: "jgarage", label: "Cozy Garage", mode: "dark", secret: true, swatch: { bg: "hsl(28 22% 12%)", primary: "hsl(32 92% 60%)", accent: "hsl(182 58% 52%)" } },
  { id: "toybox", label: "Toy Box", mode: "light", secret: true, swatch: { bg: "hsl(35 40% 95%)", primary: "hsl(8 82% 54%)", accent: "hsl(210 80% 52%)" } },
];

export const THEME_MAP: Record<string, ThemeDef> = Object.fromEntries(THEMES.map((t) => [t.id, t]));
export const SECRET_THEME_IDS = THEMES.filter((t) => t.secret).map((t) => t.id);
export const BASE_THEME_IDS = THEMES.filter((t) => !t.secret && !t.season).map((t) => t.id);

export function buildPalette(def: ThemeDef): ThemeColors {
  const base = def.mode === "dark" ? darkBase : lightBase;
  const { bg, primary, accent } = def.swatch;
  const isDark = def.mode === "dark";
  return {
    ...base,
    surface: css(parseHsl(bg).h, parseHsl(bg).s, parseHsl(bg).l),
    surfaceSecondary: isDark ? shiftL(bg, 6) : shiftL(bg, 100 - parseHsl(bg).l > 4 ? 2 : 0),
    surfaceTertiary: isDark ? shiftL(bg, 11) : shiftL(bg, -5, -6),
    border: isDark ? shiftL(bg, 18, -4) : shiftL(bg, -14, -4),
    borderStrong: isDark ? shiftL(bg, 26, -4) : shiftL(bg, -22, -4),
    divider: isDark ? shiftL(bg, 10) : shiftL(bg, -8, -4),
    brand: css(parseHsl(primary).h, parseHsl(primary).s, parseHsl(primary).l),
    brandPrimary: css(parseHsl(primary).h, parseHsl(primary).s, parseHsl(primary).l),
    onBrand: onColor(primary),
    onBrandPrimary: onColor(primary),
    brandTertiary: css(parseHsl(accent).h, parseHsl(accent).s, parseHsl(accent).l),
    onBrandTertiary: onColor(accent),
    accent: css(parseHsl(accent).h, parseHsl(accent).s, parseHsl(accent).l),
    onAccent: onColor(accent),
    brandSecondary: css(parseHsl(accent).h, parseHsl(accent).s, parseHsl(accent).l),
    onBrandSecondary: onColor(accent),
  };
}

const PALETTE_CACHE: Record<string, ThemeColors> = {};
function paletteFor(id: string): ThemeColors {
  if (!PALETTE_CACHE[id]) PALETTE_CACHE[id] = buildPalette(THEME_MAP[id] || THEME_MAP.sunny);
  return PALETTE_CACHE[id];
}

// ---------- Typography / spacing ----------
export const fonts = {
  heading: "Fredoka-SemiBold", headingBold: "Fredoka-Bold", pixel: "VT323-Regular",
  body: "Nunito-Regular", bodySemi: "Nunito-SemiBold", bodyBold: "Nunito-Bold",
};
export const radius = { sm: 8, md: 12, lg: 16, xl: 22, pill: 999 };
export const space = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 };

// ---------- Context ----------
type ThemeCtx = {
  themeId: string;
  colors: ThemeColors;
  scheme: ColorScheme;
  setTheme: (id: string) => void;
  unlocked: string[];
  refreshUnlocked: () => void;
};
const Ctx = createContext<ThemeCtx | null>(null);

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [themeId, setThemeId] = useState<string>("sunny");
  const [unlocked, setUnlocked] = useState<string[]>([]);

  useEffect(() => {
    (async () => {
      const saved = await storage.getItem<string>(THEME_KEY, "sunny");
      if (saved && THEME_MAP[saved]) setThemeId(saved);
    })();
  }, []);

  const refreshUnlocked = useCallback(() => {
    api.get("/themes/unlocked").then((r) => setUnlocked(r?.unlocked || [])).catch(() => {});
  }, []);
  useEffect(() => { refreshUnlocked(); }, [refreshUnlocked]);

  const setTheme = useCallback((id: string) => {
    if (!THEME_MAP[id]) return;
    setThemeId(id);
    storage.setItem(THEME_KEY, id);
  }, []);

  const def = THEME_MAP[themeId] || THEME_MAP.sunny;
  const value = useMemo<ThemeCtx>(() => ({
    themeId,
    colors: paletteFor(themeId),
    scheme: def.mode,
    setTheme,
    unlocked,
    refreshUnlocked,
  }), [themeId, def.mode, setTheme, unlocked, refreshUnlocked]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useTheme(): { scheme: ColorScheme; colors: ThemeColors } {
  const ctx = useContext(Ctx);
  if (!ctx) return { scheme: "light", colors: lightBase };
  return { scheme: ctx.scheme, colors: ctx.colors };
}

export function useThemeController(): ThemeCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useThemeController must be used within ThemeProvider");
  return ctx;
}

export function makeStyles<T extends StyleSheet.NamedStyles<T> | StyleSheet.NamedStyles<any>>(
  factory: (colors: ThemeColors) => T & StyleSheet.NamedStyles<any>,
): () => T {
  return function useStyles(): T {
    const { colors } = useTheme();
    return useMemo(() => StyleSheet.create(factory(colors)), [colors]);
  };
}
