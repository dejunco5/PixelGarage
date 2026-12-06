import React, { forwardRef } from "react";
import { View, StyleSheet, Image } from "react-native";
import { Text } from "@/src/components/Text";
import { mediaUrl } from "@/src/api/client";
import { fonts, radius } from "@/src/theme";

// Fixed-palette cards (independent of the app theme) so shared images always
// look on-brand. Rendered off-screen and captured to an image for sharing.
const PAPER = "#FFFDF8";
const INK = "#2C2321";
const CORAL = "#E17C60";
const MUTED = "#8A7B74";

export const PolaroidCard = forwardRef<View, { vehicle: any }>(({ vehicle }, ref) => {
  const uri = mediaUrl(vehicle?.sprite_image || vehicle?.original_image);
  return (
    <View ref={ref} collapsable={false} style={styles.polaroid}>
      <View style={styles.photo}>
        {uri ? <Image source={{ uri }} style={styles.photoImg} resizeMode="cover" /> : null}
      </View>
      <View style={styles.caption}>
        <Text style={[styles.title, { color: INK }]} numberOfLines={1}>
          {vehicle?.make} {vehicle?.model}
        </Text>
        <Text style={[styles.sub, { color: MUTED }]} numberOfLines={1}>
          {[vehicle?.year, vehicle?.trim, vehicle?.color].filter(Boolean).join(" · ") || vehicle?.vehicle_type || ""}
        </Text>
      </View>
      <View style={styles.footer}>
        <Text style={[styles.brand, { color: CORAL }]}>PIXELGARAGE</Text>
      </View>
    </View>
  );
});
PolaroidCard.displayName = "PolaroidCard";

export const CollageCard = forwardRef<View, { vehicles: any[]; name?: string; total?: number }>(({ vehicles, name, total }, ref) => {
  const tiles = (vehicles || []).slice(0, 9);
  return (
    <View ref={ref} collapsable={false} style={styles.collage}>
      <Text style={[styles.collageTitle, { color: INK }]} numberOfLines={1}>
        {name ? `${name}'s Garage` : "My Garage"}
      </Text>
      <Text style={[styles.sub, { color: MUTED, textAlign: "center", marginBottom: 12 }]}>
        {total ?? vehicles?.length ?? 0} vehicles collected
      </Text>
      <View style={styles.grid}>
        {tiles.map((v, i) => {
          const uri = mediaUrl(v?.sprite_image || v?.original_image);
          return (
            <View key={v?.id || i} style={styles.tile}>
              {uri ? <Image source={{ uri }} style={styles.tileImg} resizeMode="cover" /> : null}
            </View>
          );
        })}
      </View>
      <Text style={[styles.brand, { color: CORAL, marginTop: 14 }]}>PIXELGARAGE</Text>
    </View>
  );
});
CollageCard.displayName = "CollageCard";

// Wrapper that positions the card far off-screen so it lays out but isn't seen.
export function OffscreenCapture({ children }: { children: React.ReactNode }) {
  return <View style={styles.offscreen} pointerEvents="none">{children}</View>;
}

const styles = StyleSheet.create({
  offscreen: { position: "absolute", left: -2000, top: 0 },
  polaroid: { width: 340, backgroundColor: PAPER, padding: 16, paddingBottom: 12, borderRadius: 6 },
  photo: { width: "100%", aspectRatio: 1.25, backgroundColor: "#EFE7DC", borderRadius: 3, overflow: "hidden" },
  photoImg: { width: "100%", height: "100%" },
  caption: { marginTop: 14 },
  title: { fontFamily: fonts.headingBold, fontSize: 24 },
  sub: { fontFamily: fonts.body, fontSize: 14, marginTop: 2 },
  footer: { marginTop: 10, alignItems: "flex-end" },
  brand: { fontFamily: fonts.pixel, fontSize: 18, letterSpacing: 2 },
  collage: { width: 360, backgroundColor: PAPER, padding: 20, borderRadius: 10, alignItems: "center" },
  collageTitle: { fontFamily: fonts.headingBold, fontSize: 26, textAlign: "center" },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 8, justifyContent: "center" },
  tile: { width: 100, height: 76, borderRadius: radius.sm, overflow: "hidden", backgroundColor: "#EFE7DC" },
  tileImg: { width: "100%", height: "100%" },
});
