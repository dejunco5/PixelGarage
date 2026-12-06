import React, { useMemo } from "react";
import { View, StyleSheet, Platform, ViewStyle } from "react-native";
import { MapPin } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { useTheme, radius } from "@/src/theme";
import { LatLng } from "@/src/utils/geo";

let MapView: any = null;
let Marker: any = null;
let Polyline: any = null;
if (Platform.OS !== "web") {
  try {
    const maps = require("react-native-maps");
    MapView = maps.default;
    Marker = maps.Marker;
    Polyline = maps.Polyline;
  } catch {
    MapView = null;
  }
}

// Renders a route polyline + optional markers on native; a labelled placeholder
// on the web preview (react-native-maps is native-only).
export function MapCanvas({
  path,
  markers,
  style,
  followLast = false,
}: {
  path?: LatLng[];
  markers?: { lat: number; lng: number; title?: string; color?: string }[];
  style?: ViewStyle;
  followLast?: boolean;
}) {
  const { colors } = useTheme();
  const pts = path || [];

  const region = useMemo(() => {
    const all = [...pts, ...(markers || []).map((m) => ({ lat: m.lat, lng: m.lng }))];
    if (all.length === 0) return { latitude: 39.5, longitude: -98.35, latitudeDelta: 40, longitudeDelta: 40 };
    const lats = all.map((p) => p.lat);
    const lngs = all.map((p) => p.lng);
    const minLat = Math.min(...lats), maxLat = Math.max(...lats);
    const minLng = Math.min(...lngs), maxLng = Math.max(...lngs);
    return {
      latitude: (minLat + maxLat) / 2,
      longitude: (minLng + maxLng) / 2,
      latitudeDelta: Math.max(0.01, (maxLat - minLat) * 1.6),
      longitudeDelta: Math.max(0.01, (maxLng - minLng) * 1.6),
    };
  }, [pts, markers]);

  if (MapView) {
    const last = pts[pts.length - 1];
    return (
      <MapView
        style={[styles.map, style]}
        region={followLast && last ? { latitude: last.lat, longitude: last.lng, latitudeDelta: 0.01, longitudeDelta: 0.01 } : undefined}
        initialRegion={region}
        showsUserLocation
      >
        {pts.length > 1 ? (
          <Polyline coordinates={pts.map((p) => ({ latitude: p.lat, longitude: p.lng }))} strokeColor={colors.brandPrimary} strokeWidth={5} />
        ) : null}
        {(markers || []).map((m, i) => (
          <Marker key={i} coordinate={{ latitude: m.lat, longitude: m.lng }} title={m.title} pinColor={m.color} />
        ))}
        {pts.length > 1 ? (
          <>
            <Marker coordinate={{ latitude: pts[0].lat, longitude: pts[0].lng }} title="Start" pinColor="green" />
            <Marker coordinate={{ latitude: last.lat, longitude: last.lng }} title="End" pinColor="red" />
          </>
        ) : null}
      </MapView>
    );
  }

  // Web fallback
  return (
    <View style={[styles.fallback, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }, style]}>
      <MapPin size={34} color={colors.muted} />
      <Text variant="caption" color={colors.muted} style={{ marginTop: 8, textAlign: "center" }}>
        {pts.length > 1 ? `Route with ${pts.length} points` : (markers?.length ? `${markers.length} location(s)` : "Map preview")}
      </Text>
      <Text variant="caption" color={colors.muted} style={{ fontSize: 11, marginTop: 2 }}>
        Interactive map shows on the phone
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  map: { width: "100%", height: "100%" },
  fallback: { flex: 1, minHeight: 200, borderRadius: radius.lg, borderWidth: 1, alignItems: "center", justifyContent: "center", padding: 20 },
});
