import React from "react";
import { View, Pressable, StyleSheet } from "react-native";
import { Tabs, useRouter, usePathname } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import * as Haptics from "expo-haptics";
import { Home, Map, Camera, Users, Warehouse } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { useTheme } from "@/src/theme";

const TABS = [
  { name: "index", href: "/(tabs)", label: "Home", Icon: Home, testid: "nav-home" },
  { name: "map", href: "/(tabs)/map", label: "Map", Icon: Map, testid: "nav-map" },
  { name: "capture", href: "/(tabs)/capture", label: "Capture", Icon: Camera, testid: "nav-capture", center: true },
  { name: "feed", href: "/(tabs)/feed", label: "Community", Icon: Users, testid: "nav-feed" },
  { name: "garage", href: "/(tabs)/garage", label: "Garage", Icon: Warehouse, testid: "nav-garage" },
] as const;

function CustomTabBar({ state }: any) {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const pathname = usePathname();

  const activeName = state?.routes?.[state.index]?.name;

  return (
    <View
      style={[
        styles.bar,
        { backgroundColor: colors.surfaceSecondary, borderTopColor: colors.border, paddingBottom: Math.max(insets.bottom, 8) },
      ]}
    >
      {TABS.map((tab) => {
        const isActive = activeName ? activeName === tab.name : tab.name === "index" ? pathname === "/" : pathname.endsWith(`/${tab.name}`);
        const onPress = () => {
          Haptics.selectionAsync().catch(() => {});
          router.navigate(tab.href as any);
        };
        const color = isActive ? colors.brandPrimary : colors.muted;

        if ((tab as any).center) {
          return (
            <Pressable key={tab.name} testID={tab.testid} onPress={onPress} style={styles.centerWrap}>
              <View style={[styles.centerBtn, { backgroundColor: colors.brandPrimary, borderColor: colors.surfaceSecondary }]}>
                <tab.Icon size={28} color={colors.onBrandPrimary} strokeWidth={2.4} />
              </View>
              <Text variant="caption" color={color} style={styles.centerLabel}>
                {tab.label}
              </Text>
            </Pressable>
          );
        }
        return (
          <Pressable key={tab.name} testID={tab.testid} onPress={onPress} style={styles.tab}>
            <tab.Icon size={23} color={color} strokeWidth={isActive ? 2.6 : 2} />
            <Text variant="caption" color={color} style={styles.label}>
              {tab.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export default function TabsLayout() {
  return (
    <Tabs tabBar={(props) => <CustomTabBar {...props} />} screenOptions={{ headerShown: false }}>
      {TABS.map((t) => (
        <Tabs.Screen key={t.name} name={t.name} />
      ))}
    </Tabs>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: "row",
    borderTopWidth: 1,
    paddingTop: 8,
    alignItems: "flex-end",
    justifyContent: "space-around",
  },
  tab: { flex: 1, alignItems: "center", justifyContent: "center", gap: 3, paddingVertical: 2 },
  label: { fontSize: 11 },
  centerWrap: { flex: 1, alignItems: "center", justifyContent: "flex-end", gap: 3 },
  centerBtn: {
    width: 58,
    height: 58,
    borderRadius: 29,
    alignItems: "center",
    justifyContent: "center",
    marginTop: -26,
    borderWidth: 4,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.2,
    shadowRadius: 6,
    elevation: 6,
  },
  centerLabel: { fontSize: 11 },
});
