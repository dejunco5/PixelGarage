import React from "react";
import { View, StyleSheet, Pressable } from "react-native";
import { Check, Lock, Palette } from "lucide-react-native";
import { Screen } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { THEMES, BASE_THEME_IDS, SECRET_THEME_IDS, THEME_MAP, buildPalette, useThemeController, useTheme, space, radius } from "@/src/theme";

export default function ThemesScreen() {
  const { colors } = useTheme();
  const { themeId, setTheme, unlocked } = useThemeController();

  const Swatch = ({ id, locked }: { id: string; locked?: boolean }) => {
    const def = THEME_MAP[id];
    const pal = buildPalette(def);
    const active = themeId === id;
    return (
      <Pressable
        testID={`theme-${id}`}
        disabled={locked}
        onPress={() => setTheme(id)}
        style={[styles.card, { backgroundColor: pal.surface, borderColor: active ? colors.brandPrimary : colors.border, borderWidth: active ? 3 : 1 }]}
      >
        <View style={styles.dots}>
          <View style={[styles.dot, { backgroundColor: pal.brandPrimary }]} />
          <View style={[styles.dot, { backgroundColor: pal.accent }]} />
          <View style={[styles.dot, { backgroundColor: pal.surfaceTertiary }]} />
        </View>
        <Text variant="bodySemi" color={pal.onSurface} style={{ fontSize: 13 }} numberOfLines={1}>
          {def.label}
        </Text>
        {locked ? (
          <View style={[styles.corner, { backgroundColor: colors.surfaceTertiary }]}>
            <Lock size={13} color={colors.muted} />
          </View>
        ) : active ? (
          <View style={[styles.corner, { backgroundColor: colors.brandPrimary }]}>
            <Check size={14} color={colors.onBrandPrimary} strokeWidth={3} />
          </View>
        ) : null}
      </Pressable>
    );
  };

  const lockedSecrets = SECRET_THEME_IDS.filter((id) => !unlocked.includes(id));
  const unlockedSecrets = SECRET_THEME_IDS.filter((id) => unlocked.includes(id));

  return (
    <Screen scroll>
      <AppHeader title="Themes" subtitle="Personalise" back />

      <View style={styles.intro}>
        <Palette size={18} color={colors.brandPrimary} />
        <Text variant="caption" color={colors.muted} style={{ flex: 1, marginLeft: 8 }}>
          Pick a look for your garage. Keep collecting and driving to unlock secret themes.
        </Text>
      </View>

      <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={styles.heading}>
        Themes
      </Text>
      <View style={styles.grid}>
        {BASE_THEME_IDS.map((id) => (
          <Swatch key={id} id={id} />
        ))}
      </View>

      {unlockedSecrets.length > 0 ? (
        <>
          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={styles.heading}>
            Unlocked secrets
          </Text>
          <View style={styles.grid}>
            {unlockedSecrets.map((id) => (
              <Swatch key={id} id={id} />
            ))}
          </View>
        </>
      ) : null}

      {lockedSecrets.length > 0 ? (
        <>
          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={styles.heading}>
            Locked ({lockedSecrets.length})
          </Text>
          <View style={styles.grid}>
            {lockedSecrets.map((id) => (
              <Swatch key={id} id={id} locked />
            ))}
          </View>
        </>
      ) : null}
      <View style={{ height: 20 }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  intro: { flexDirection: "row", alignItems: "center", marginTop: 4, marginBottom: space.md },
  heading: { marginTop: space.lg, marginBottom: 10 },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 12 },
  card: { width: "47%", borderRadius: radius.lg, padding: 14, minHeight: 92, justifyContent: "space-between" },
  dots: { flexDirection: "row", gap: 6, marginBottom: 14 },
  dot: { width: 22, height: 22, borderRadius: 11 },
  corner: { position: "absolute", top: 10, right: 10, width: 26, height: 26, borderRadius: 13, alignItems: "center", justifyContent: "center" },
});
