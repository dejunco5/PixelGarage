import React from "react";
import { View, StyleSheet } from "react-native";
import { Target, Check } from "lucide-react-native";
import { Screen, Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { useApiQuery } from "@/src/hooks/useApi";
import { useAuth } from "@/src/auth/AuthContext";
import { useTheme, space, radius } from "@/src/theme";

export default function Hunts() {
  const { colors } = useTheme();
  const { isAuthed } = useAuth();
  const q = useApiQuery<any>("/hunts/active", { enabled: isAuthed, key: ["/hunts/active"] });

  const hunt = q.data?.active;

  return (
    <Screen scroll>
      <AppHeader title="Hunts" subtitle="Seasonal challenges" back />
      {!isAuthed ? (
        <EmptyState icon={<Target size={44} color={colors.muted} />} title="Join the hunt" message="Sign in to take part in seasonal hunts." />
      ) : q.isLoading ? (
        <Loading />
      ) : q.isError ? (
        <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />
      ) : !hunt ? (
        <EmptyState icon={<Target size={44} color={colors.muted} />} title="No active hunt" message="There's no hunt running right now. Check back during holidays and special events!" />
      ) : (
        <>
          <View style={[styles.banner, { backgroundColor: colors.brandPrimary }]}>
            <Target size={28} color={colors.onBrandPrimary} />
            <Text variant="h2" color={colors.onBrandPrimary} style={{ marginTop: 8 }}>
              {hunt.title}
            </Text>
            <Text variant="caption" color={colors.onBrandPrimary} style={{ opacity: 0.9, marginTop: 2 }}>
              {hunt.completed ? "Completed! 🎉" : `${(hunt.steps || []).filter((s: any) => s.done).length} / ${(hunt.steps || []).length} steps done`}
            </Text>
          </View>

          <View style={{ marginTop: space.lg }}>
            {(hunt.steps || []).map((s: any) => {
              const pct = s.target ? Math.min(100, Math.round((s.progress / s.target) * 100)) : s.done ? 100 : 0;
              return (
                <Card key={s.id} style={{ marginBottom: 10 }}>
                  <View style={styles.stepRow}>
                    <View style={[styles.check, { backgroundColor: s.done ? colors.success : colors.surfaceTertiary }]}>
                      {s.done ? <Check size={15} color={colors.onSuccess} strokeWidth={3} /> : null}
                    </View>
                    <View style={{ flex: 1 }}>
                      <Text variant="bodySemi" style={s.done ? { textDecorationLine: "line-through", color: colors.muted } : undefined}>
                        {s.text}
                      </Text>
                      <View style={[styles.track, { backgroundColor: colors.surfaceTertiary }]}>
                        <View style={[styles.fill, { width: `${pct}%`, backgroundColor: s.done ? colors.success : colors.brandPrimary }]} />
                      </View>
                      <Text variant="caption" color={colors.muted} style={{ marginTop: 4 }}>
                        {s.progress} / {s.target}
                      </Text>
                    </View>
                  </View>
                </Card>
              );
            })}
          </View>
        </>
      )}
      <View style={{ height: 20 }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  banner: { borderRadius: radius.xl, padding: 20, alignItems: "center", marginTop: 4 },
  stepRow: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  check: { width: 26, height: 26, borderRadius: 13, alignItems: "center", justifyContent: "center", marginTop: 2 },
  track: { height: 8, borderRadius: 4, marginTop: 8, overflow: "hidden" },
  fill: { height: "100%", borderRadius: 4 },
});
