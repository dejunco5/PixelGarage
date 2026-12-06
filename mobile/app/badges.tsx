import React from "react";
import { View, StyleSheet } from "react-native";
import { Award, Lock } from "lucide-react-native";
import { Screen, Loading, ErrorState } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { useApiQuery } from "@/src/hooks/useApi";
import { useTheme, space, radius } from "@/src/theme";

const TIER_COLORS: Record<string, string> = {};

export default function Badges() {
  const { colors } = useTheme();
  const q = useApiQuery<any>("/profile");

  if (q.isLoading) return <Screen><AppHeader title="Badges" back /><Loading /></Screen>;
  if (q.isError) return <Screen><AppHeader title="Badges" back /><ErrorState message={q.error?.message} onRetry={() => q.refetch()} /></Screen>;

  const badges: any[] = q.data?.badges || [];
  const earned = badges.filter((b) => b.earned);
  const level = q.data?.level;

  return (
    <Screen scroll>
      <AppHeader title="Badges" subtitle={`${earned.length} / ${badges.length} earned`} back />

      {level ? (
        <Card style={{ marginTop: space.md }}>
          <View style={styles.levelRow}>
            <View style={[styles.levelBadge, { backgroundColor: colors.brandPrimary }]}>
              <Text variant="h3" color={colors.onBrandPrimary}>
                {level.level ?? level.current_level ?? 1}
              </Text>
            </View>
            <View style={{ flex: 1 }}>
              <Text variant="eyebrow" color={colors.brandPrimary}>
                Level {level.level ?? level.current_level ?? 1}
              </Text>
              <Text variant="bodySemi">{level.title || level.name || "Collector"}</Text>
            </View>
          </View>
        </Card>
      ) : null}

      <View style={styles.grid}>
        {badges.map((b) => (
          <View key={b.id} style={[styles.badge, { backgroundColor: colors.surfaceSecondary, borderColor: b.earned ? colors.brandTertiary : colors.border, opacity: b.earned ? 1 : 0.6 }]}>
            <View style={[styles.icon, { backgroundColor: b.earned ? colors.brandTertiary : colors.surfaceTertiary }]}>
              {b.earned ? <Award size={22} color={colors.onBrandTertiary} /> : <Lock size={18} color={colors.muted} />}
            </View>
            <Text variant="caption" style={{ fontSize: 13, textAlign: "center", marginTop: 8 }} numberOfLines={2}>
              {b.name}
            </Text>
            <Text variant="caption" color={colors.muted} style={{ fontSize: 11, textAlign: "center", marginTop: 2 }} numberOfLines={2}>
              {b.description}
            </Text>
          </View>
        ))}
      </View>
      <View style={{ height: 20 }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  levelRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  levelBadge: { width: 48, height: 48, borderRadius: 24, alignItems: "center", justifyContent: "center" },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 10, marginTop: space.lg },
  badge: { width: "31.5%", borderWidth: 1.5, borderRadius: radius.md, padding: 10, alignItems: "center" },
  icon: { width: 44, height: 44, borderRadius: 22, alignItems: "center", justifyContent: "center" },
});
