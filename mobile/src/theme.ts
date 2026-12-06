// PixelGarage design tokens — mirrors /app/frontend/src/index.css (default
// "sunset" theme as light, "midnight" theme as dark). Warm, playful, retro-game
// personality: coral primary, sage secondary, pixel VT323 labels.

import { useMemo } from "react";
import { Appearance, StyleSheet, useColorScheme } from "react-native";

export type ColorScheme = "light" | "dark";

const light = {
  surface: "#FCFBF8", // --background (warm off-white)
  onSurface: "#2C2321", // --foreground
  surfaceSecondary: "#FFFFFF", // --card
  onSurfaceSecondary: "#2C2321",
  surfaceTertiary: "#F5F1EB", // --muted
  onSurfaceTertiary: "#70605C", // --muted-foreground
  surfaceInverse: "#2C2321",
  onSurfaceInverse: "#FCFBF8",
  muted: "#70605C",

  brand: "#E17C60",
  onBrand: "#FFFFFF",
  brandPrimary: "#E17C60", // --primary (coral)
  onBrandPrimary: "#FFFFFF",
  brandSecondary: "#7FB89C", // --secondary (sage)
  onBrandSecondary: "#1E2B23",
  brandTertiary: "#F6CE8C", // --accent (warm honey)
  onBrandTertiary: "#2C2321",
  accent: "#F6CE8C",
  onAccent: "#2C2321",

  success: "#15803D",
  onSuccess: "#FFFFFF",
  warning: "#B45309",
  onWarning: "#FFFFFF",
  error: "#DF3A3A", // --destructive
  onError: "#FFFFFF",
  info: "#1D4ED8",
  onInfo: "#FFFFFF",

  border: "#DAD0C8", // --border
  borderStrong: "#C9BBB0",
  divider: "#E6DED5",
};

const dark: typeof light = {
  surface: "#1F1A24", // midnight --background
  onSurface: "#FCFBF8",
  surfaceSecondary: "#2C2230", // --card
  onSurfaceSecondary: "#FCFBF8",
  surfaceTertiary: "#39343F", // --muted
  onSurfaceTertiary: "#C4BBA8",
  surfaceInverse: "#FCFBF8",
  onSurfaceInverse: "#1F1A24",
  muted: "#C4BBA8",

  brand: "#F4A362",
  onBrand: "#1F1A24",
  brandPrimary: "#F4A362", // --primary (warm orange)
  onBrandPrimary: "#1F1A24",
  brandSecondary: "#36BBA9", // --secondary (teal)
  onBrandSecondary: "#06201C",
  brandTertiary: "#EBC46A", // --accent
  onBrandTertiary: "#1F1A24",
  accent: "#EBC46A",
  onAccent: "#1F1A24",

  success: "#4ADE80",
  onSuccess: "#06220F",
  warning: "#FBBF24",
  onWarning: "#241803",
  error: "#F0695F",
  onError: "#2A0A08",
  info: "#93C5FD",
  onInfo: "#0A1A2E",

  border: "#4B4257",
  borderStrong: "#5E5468",
  divider: "#3A333F",
};

// Typography — load these in app/_layout.tsx with expo-font.
export const fonts = {
  heading: "Fredoka-SemiBold", // section headings, titles
  headingBold: "Fredoka-Bold",
  pixel: "VT323-Regular", // eyebrow labels / retro tags
  body: "Nunito-Regular",
  bodySemi: "Nunito-SemiBold",
  bodyBold: "Nunito-Bold",
};

export const radius = { sm: 8, md: 12, lg: 16, xl: 22, pill: 999 };
export const space = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 };

export type ThemeColors = typeof light;

export const defaultScheme = "light" satisfies ColorScheme;

export const themes: { light: ThemeColors; dark?: ThemeColors } = { light, dark };

export function setColorScheme(scheme: ColorScheme | null) {
  Appearance.setColorScheme?.(scheme ?? "unspecified");
}

setColorScheme?.(themes.dark ? null : defaultScheme);

export function useTheme(): { scheme: ColorScheme; colors: ThemeColors } {
  const system = useColorScheme();
  const scheme: ColorScheme = (system === "light" || system === "dark") && themes[system] ? system : defaultScheme;
  return { scheme, colors: themes[scheme] ?? themes.light };
}

export function makeStyles<T extends StyleSheet.NamedStyles<T> | StyleSheet.NamedStyles<any>>(
  factory: (colors: ThemeColors) => T & StyleSheet.NamedStyles<any>,
): () => T {
  return function useStyles(): T {
    const { colors } = useTheme();
    return useMemo(() => StyleSheet.create(factory(colors)), [colors]);
  };
}
