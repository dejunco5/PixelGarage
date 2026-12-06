import React from "react";
import { Text as RNText, TextProps, StyleSheet } from "react-native";
import { fonts, useTheme } from "@/src/theme";

type Variant = "h1" | "h2" | "h3" | "title" | "body" | "bodySemi" | "bodyBold" | "caption" | "eyebrow";

const sizing: Record<Variant, { fontFamily: string; fontSize: number; lineHeight?: number; letterSpacing?: number }> = {
  h1: { fontFamily: fonts.headingBold, fontSize: 32, lineHeight: 38 },
  h2: { fontFamily: fonts.heading, fontSize: 24, lineHeight: 30 },
  h3: { fontFamily: fonts.heading, fontSize: 19, lineHeight: 25 },
  title: { fontFamily: fonts.heading, fontSize: 16, lineHeight: 22 },
  body: { fontFamily: fonts.body, fontSize: 15, lineHeight: 22 },
  bodySemi: { fontFamily: fonts.bodySemi, fontSize: 15, lineHeight: 22 },
  bodyBold: { fontFamily: fonts.bodyBold, fontSize: 15, lineHeight: 22 },
  caption: { fontFamily: fonts.body, fontSize: 13, lineHeight: 18 },
  eyebrow: { fontFamily: fonts.pixel, fontSize: 15, letterSpacing: 2 },
};

export function Text({
  variant = "body",
  color,
  style,
  children,
  ...rest
}: TextProps & { variant?: Variant; color?: string }) {
  const { colors } = useTheme();
  const base = sizing[variant];
  const defaultColor = variant === "eyebrow" || variant === "caption" ? colors.muted : colors.onSurface;
  return (
    <RNText style={[base, { color: color || defaultColor }, style]} {...rest}>
      {variant === "eyebrow" && typeof children === "string" ? children.toUpperCase() : children}
    </RNText>
  );
}

export const textStyles = StyleSheet.create({});
