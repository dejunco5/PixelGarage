import React, { useMemo, useState } from "react";
import { View, StyleSheet, Platform, FlatList, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { MapPin, Car } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { useAuth } from "@/src/auth/AuthContext";
import { useTheme, space, radius } from "@/src/theme";

// react-native-maps is native-only; guard it so the web preview never crashes.
let MapView: any = null;
let Marker: any = null;
if (Platform.OS !== "web") {
  try {
    const maps = require("react-native-maps");
    MapView = maps.default;
    Marker = maps.Marker;
  } catch {
    MapView = null;
  }
}

export default function MapScreen() {
  const { colors } = useTheme();
  const router = useRouter();
  const { ready, user } = useAuth();
  const q = useApiQuery<any[]>("/map/points", { enabled: ready, key: ["/map/points"] });

  const myUid = user && !user.is_guest ? user.user_id : null;
  const [mineOnly, setMineOnly] = useState(false);
  const allPoints = useMemo(() => (q.data || []).filter((p) => typeof p.lat === "number" && typeof p.lng === "number"), [q.data]);
  const points = useMemo(() => (mineOnly && myUid ? allPoints.filter((p) => p.user_id === myUid) : allPoints), [allPoints, mineOnly, myUid]);

  const initialRegion = useMemo(() => {
    if (points.length > 0) {
      return { latitude: points[0].lat, longitude: points[0].lng, latitudeDelta: 0.5, longitudeDelta: 0.5 };
    }
    return { latitude: 39.5, longitude: -98.35, latitudeDelta: 40, longitudeDelta: 40 };
  }, [points]);

  const body = () => {
    if (q.isLoading) return <Loading label="Loading the map…" />;
    if (q.isError) return <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />;
    if (points.length === 0) {
      return <EmptyState icon={<MapPin size={44} color={colors.muted} />} title={mineOnly ? "No pins of yours yet" : "No spots yet"} message={mineOnly ? "Cars you capture with a location show up here." : "Cars you capture with a location appear here."} />;
    }

    if (MapView) {
      return (
        <MapView style={StyleSheet.absoluteFill} initialRegion={initialRegion} showsUserLocation showsPointsOfInterest={false}>
          {points.map((p) => (
            <Marker
              key={p.id}
              coordinate={{ latitude: p.lat, longitude: p.lng }}
              title={`${p.make} ${p.model}`}
              description={[p.year, p.color].filter(Boolean).join(" · ")}
              onCalloutPress={() => router.push({ pathname: "/vehicle/[id]", params: { id: p.id } })}
            />
          ))}
        </MapView>
      );
    }

    // Web fallback: a list of recent spotted cars with locations.
    return (
      <FlatList
        data={points}
        keyExtractor={(p) => p.id}
        contentContainerStyle={{ padding: space.lg }}
        renderItem={({ item }) => (
          <Pressable onPress={() => router.push({ pathname: "/vehicle/[id]", params: { id: item.id } })} style={[styles.row, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
            <View style={[styles.pin, { backgroundColor: colors.brandPrimary }]}>
              <Car size={18} color={colors.onBrandPrimary} />
            </View>
            <View style={{ flex: 1 }}>
              <Text variant="bodySemi">
                {item.make} {item.model}
              </Text>
              <Text variant="caption" color={colors.muted}>
                {item.lat.toFixed(3)}, {item.lng.toFixed(3)}
              </Text>
            </View>
          </Pressable>
        )}
      />
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Map" subtitle={`${points.length} ${mineOnly ? "yours" : "spotted"}`} showAvatar />
        {myUid ? (
          <View style={styles.filterRow}>
            <Pressable
              testID="map-filter-mine"
              onPress={() => setMineOnly((v) => !v)}
              style={[
                styles.chip,
                {
                  borderColor: mineOnly ? colors.brandPrimary : colors.border,
                  backgroundColor: mineOnly ? colors.brandPrimary : colors.surfaceSecondary,
                },
              ]}
            >
              <Car size={14} color={mineOnly ? colors.onBrandPrimary : colors.muted} />
              <Text variant="caption" color={mineOnly ? colors.onBrandPrimary : colors.onSurface}>
                My pins
              </Text>
            </Pressable>
          </View>
        ) : null}
      </View>
      <View style={styles.body}>{body()}</View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  body: { flex: 1, overflow: "hidden" },
  row: { flexDirection: "row", alignItems: "center", gap: 12, borderWidth: 1, borderRadius: radius.md, padding: 14, marginBottom: 10 },
  pin: { width: 36, height: 36, borderRadius: 18, alignItems: "center", justifyContent: "center" },
  filterRow: { flexDirection: "row", gap: 8, marginBottom: 10 },
  chip: { flexDirection: "row", alignItems: "center", gap: 6, borderWidth: 2, borderRadius: 999, paddingHorizontal: 12, paddingVertical: 7 },
});
