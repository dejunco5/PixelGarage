import React from "react";
import { View, StyleSheet, Image } from "react-native";
import { useLocalSearchParams } from "expo-router";
import { Lightbulb, Car } from "lucide-react-native";
import { Screen, Loading, ErrorState } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { useApiQuery } from "@/src/hooks/useApi";
import { mediaUrl } from "@/src/api/client";
import { useTheme, space, radius } from "@/src/theme";

export default function EncyclopediaDetail() {
  const { colors } = useTheme();
  const { key } = useLocalSearchParams<{ key: string }>();
  const q = useApiQuery<any>(`/encyclopedia/${key}`, { key: ["/encyclopedia-item", key] });

  if (q.isLoading) return <Screen><AppHeader title="Vehicle" back /><Loading /></Screen>;
  if (q.isError || !q.data) return <Screen><AppHeader title="Vehicle" back /><ErrorState message={q.error?.message} onRetry={() => q.refetch()} /></Screen>;

  const d = q.data;
  const facts: string[] = Array.isArray(d.fun_facts) ? d.fun_facts : d.fun_facts ? [d.fun_facts] : [];

  return (
    <Screen scroll>
      <AppHeader title={`${d.make} ${d.model}`} subtitle={d.vehicle_type || "Encyclopedia"} back />
      <View style={[styles.imgWrap, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
        {d.image ? <Image source={{ uri: mediaUrl(d.image) }} style={styles.img} resizeMode="cover" /> : <Car size={44} color={colors.muted} />}
      </View>

      <View style={styles.specRow}>
        {d.generation ? <Spec label="Generation" value={d.generation} /> : null}
        {d.year_range ? <Spec label="Years" value={d.year_range} /> : null}
      </View>
      {d.trim ? (
        <View style={styles.specRow}>
          <Spec label="Trim" value={d.trim} />
        </View>
      ) : null}

      {d.description ? (
        <Card style={{ marginTop: space.md }}>
          <Text variant="body" color={colors.onSurfaceSecondary}>
            {d.description}
          </Text>
        </Card>
      ) : null}

      {facts.length > 0 ? (
        <View style={{ marginTop: space.lg }}>
          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginBottom: 10 }}>
            Fun facts
          </Text>
          {facts.map((f, i) => (
            <Card key={i} style={{ marginBottom: 10 }}>
              <View style={styles.factRow}>
                <Lightbulb size={18} color={colors.brandTertiary} />
                <Text variant="body" color={colors.onSurfaceSecondary} style={{ flex: 1, marginLeft: 10 }}>
                  {f}
                </Text>
              </View>
            </Card>
          ))}
        </View>
      ) : null}
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function Spec({ label, value }: { label: string; value: string }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.spec, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
      <Text variant="eyebrow" color={colors.muted} style={{ fontSize: 12 }}>
        {label}
      </Text>
      <Text variant="bodySemi" style={{ marginTop: 2 }}>
        {value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  imgWrap: { aspectRatio: 1.5, borderRadius: radius.lg, overflow: "hidden", borderWidth: 1, alignItems: "center", justifyContent: "center", marginTop: 4 },
  img: { width: "100%", height: "100%" },
  specRow: { flexDirection: "row", gap: 10, marginTop: 10 },
  spec: { flex: 1, borderWidth: 1, borderRadius: radius.md, padding: 12 },
  factRow: { flexDirection: "row", alignItems: "flex-start" },
});
