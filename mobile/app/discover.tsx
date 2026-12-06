import React from "react";
import { View, StyleSheet, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { BookOpen, CalendarDays, Target, Route as RouteIcon, ChevronRight, Trophy } from "lucide-react-native";
import { Screen } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { useTheme, space, radius } from "@/src/theme";

export default function Discover() {
  const { colors } = useTheme();
  const router = useRouter();

  const items = [
    { icon: <BookOpen size={24} color={colors.onBrandPrimary} />, bg: colors.brandPrimary, title: "Encyclopedia", desc: "Browse makes, models and generations", href: "/encyclopedia" },
    { icon: <CalendarDays size={24} color={colors.onBrandSecondary} />, bg: colors.brandSecondary, title: "Events", desc: "Meets, shows & cars and coffee near you", href: "/events" },
    { icon: <Target size={24} color={colors.onBrandTertiary} />, bg: colors.brandTertiary, title: "Hunts", desc: "Seasonal challenges to collect special cars", href: "/hunts" },
    { icon: <Trophy size={24} color={colors.onBrandPrimary} />, bg: colors.brandPrimary, title: "Leaderboards", desc: "See the top collectors and explorers", href: "/leaderboard" },
    { icon: <RouteIcon size={24} color={colors.onBrandSecondary} />, bg: colors.brandSecondary, title: "My Drives", desc: "Record and revisit your routes", href: "/routes" },
  ];

  return (
    <Screen scroll>
      <AppHeader title="Discover" subtitle="Explore PixelGarage" back />
      <View style={{ marginTop: space.sm }}>
        {items.map((it) => (
          <Pressable
            key={it.title}
            testID={`discover-${it.title.toLowerCase().replace(/\s/g, "-")}`}
            onPress={() => router.push(it.href as any)}
            style={({ pressed }) => [styles.card, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border, opacity: pressed ? 0.75 : 1 }]}
          >
            <View style={[styles.icon, { backgroundColor: it.bg }]}>{it.icon}</View>
            <View style={{ flex: 1 }}>
              <Text variant="title">{it.title}</Text>
              <Text variant="caption" color={colors.muted}>
                {it.desc}
              </Text>
            </View>
            <ChevronRight size={20} color={colors.muted} />
          </Pressable>
        ))}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  card: { flexDirection: "row", alignItems: "center", gap: 14, borderWidth: 1, borderRadius: radius.lg, padding: 16, marginBottom: 12 },
  icon: { width: 52, height: 52, borderRadius: 16, alignItems: "center", justifyContent: "center" },
});
