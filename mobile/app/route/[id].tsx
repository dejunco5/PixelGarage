import React from "react";
import { View, StyleSheet, Pressable } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { Trash2, Clock, Ruler, Car } from "lucide-react-native";
import { Screen, Loading, ErrorState } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { MapCanvas } from "@/src/components/MapCanvas";
import { Text } from "@/src/components/Text";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, ApiError } from "@/src/api/client";
import { confirmAction, notifyError } from "@/src/components/notify";
import { formatDistance, formatDuration } from "@/src/utils/geo";
import { useTheme, space, radius } from "@/src/theme";

export default function RouteDetail() {
  const { colors } = useTheme();
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const qc = useQueryClient();
  const q = useApiQuery<any>(`/routes/${id}`, { key: ["/route", id] });

  const onDelete = () => {
    confirmAction("Delete drive", "This permanently removes this route.", async () => {
      try {
        await api.del(`/routes/${id}`);
        qc.invalidateQueries({ queryKey: ["/routes-list"] });
        qc.invalidateQueries({ queryKey: ["/routes/count"] });
        router.back();
      } catch (e) {
        notifyError((e as ApiError).message);
      }
    }, true);
  };

  if (q.isLoading) return <Screen><AppHeader title="Drive" back /><Loading /></Screen>;
  if (q.isError || !q.data) return <Screen><AppHeader title="Drive" back /><ErrorState message={q.error?.message} onRetry={() => q.refetch()} /></Screen>;

  const r = q.data;
  const path = (r.points || r.path || []).map((p: any) => ({ lat: p.lat, lng: p.lng }));

  return (
    <Screen scroll>
      <AppHeader title={r.name || "Drive"} subtitle={r.driven_at ? new Date(r.driven_at).toLocaleDateString() : "Route"} back />
      <View style={[styles.mapWrap, { borderColor: colors.border }]}>
        <MapCanvas path={path} />
      </View>

      <View style={styles.stats}>
        <StatCard icon={<Ruler size={18} color={colors.brandPrimary} />} value={formatDistance(r.distance_km || 0)} label="Distance" />
        <StatCard icon={<Clock size={18} color={colors.brandSecondary} />} value={r.duration_sec ? formatDuration(r.duration_sec) : "—"} label="Duration" />
      </View>

      {r.vehicle ? (
        <Card style={{ marginTop: space.md }}>
          <View style={styles.vehRow}>
            <Car size={20} color={colors.brandPrimary} />
            <Text variant="bodySemi" style={{ marginLeft: 10 }}>
              {r.vehicle.make} {r.vehicle.model}
            </Text>
          </View>
        </Card>
      ) : null}

      {r.description || r.notes ? (
        <Card style={{ marginTop: space.md }}>
          <Text variant="body" color={colors.onSurfaceSecondary}>
            {r.description || r.notes}
          </Text>
        </Card>
      ) : null}

      <View style={[styles.visRow, { borderColor: colors.border }]}>
        <Text variant="caption" color={colors.muted}>
          Visibility: {r.visibility || "private"}
        </Text>
      </View>

      <Pressable onPress={onDelete} style={styles.delete} testID="route-delete">
        <Trash2 size={18} color={colors.error} />
        <Text variant="bodySemi" color={colors.error} style={{ marginLeft: 8 }}>
          Delete drive
        </Text>
      </Pressable>
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function StatCard({ icon, value, label }: { icon: React.ReactNode; value: string; label: string }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.statCard, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
      {icon}
      <Text variant="h3" style={{ marginTop: 4 }}>
        {value}
      </Text>
      <Text variant="caption" color={colors.muted}>
        {label}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  mapWrap: { height: 240, borderRadius: radius.lg, overflow: "hidden", borderWidth: 1, marginTop: 4 },
  stats: { flexDirection: "row", gap: 10, marginTop: space.md },
  statCard: { flex: 1, borderWidth: 1, borderRadius: radius.lg, padding: 14, alignItems: "center" },
  vehRow: { flexDirection: "row", alignItems: "center" },
  visRow: { borderWidth: 1, borderRadius: radius.md, padding: 12, marginTop: space.md },
  delete: { flexDirection: "row", alignItems: "center", justifyContent: "center", marginTop: space.lg, padding: 12 },
});
