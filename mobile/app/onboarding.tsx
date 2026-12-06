import React, { useRef, useState } from "react";
import { View, StyleSheet, ScrollView, Dimensions, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Camera, Route as RouteIcon, Users } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { storage } from "@/src/utils/storage";
import { useTheme, space, radius } from "@/src/theme";

export const ONBOARDED_KEY = "pg_onboarded";
const { width } = Dimensions.get("window");

const SLIDES = [
  { Icon: Camera, title: "Capture every car", body: "Snap a photo and our AI identifies the make, model and more — or add one by hand.", bg: "brandPrimary" as const },
  { Icon: RouteIcon, title: "Track your drives", body: "Record the routes where you spot cars and watch your garage grow.", bg: "brandSecondary" as const },
  { Icon: Users, title: "Join the community", body: "Share finds, follow collectors, earn badges and climb the leaderboards.", bg: "brandTertiary" as const },
];

export default function Onboarding() {
  const { colors } = useTheme();
  const router = useRouter();
  const [index, setIndex] = useState(0);
  const scrollRef = useRef<ScrollView>(null);

  const finish = async (dest: "/(tabs)" | "/(auth)/register") => {
    await storage.setItem(ONBOARDED_KEY, true);
    router.replace(dest);
  };

  const next = () => {
    if (index < SLIDES.length - 1) {
      scrollRef.current?.scrollTo({ x: width * (index + 1), animated: true });
      setIndex(index + 1);
    } else {
      finish("/(auth)/register");
    }
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.surface }]}>
      <Pressable testID="onboarding-skip" onPress={() => finish("/(tabs)")} style={styles.skip} hitSlop={10}>
        <Text variant="bodySemi" color={colors.muted}>
          Skip
        </Text>
      </Pressable>

      <ScrollView
        ref={scrollRef}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        onMomentumScrollEnd={(e) => setIndex(Math.round(e.nativeEvent.contentOffset.x / width))}
        style={{ flexGrow: 0 }}
      >
        {SLIDES.map((s, i) => (
          <View key={i} style={[styles.slide, { width }]}>
            <View style={[styles.icon, { backgroundColor: (colors as any)[s.bg] }]}>
              <s.Icon size={56} color={s.bg === "brandTertiary" ? colors.onBrandTertiary : colors.onBrandPrimary} strokeWidth={2.2} />
            </View>
            <Text variant="h1" style={{ textAlign: "center", marginTop: 32 }}>
              {s.title}
            </Text>
            <Text variant="body" color={colors.muted} style={{ textAlign: "center", marginTop: 12, paddingHorizontal: 12 }}>
              {s.body}
            </Text>
          </View>
        ))}
      </ScrollView>

      <View style={styles.dots}>
        {SLIDES.map((_, i) => (
          <View key={i} style={[styles.dot, { backgroundColor: i === index ? colors.brandPrimary : colors.border, width: i === index ? 22 : 8 }]} />
        ))}
      </View>

      <View style={styles.footer}>
        <Button title={index < SLIDES.length - 1 ? "Next" : "Get started"} onPress={next} testID="onboarding-next" />
        <Pressable onPress={() => finish("/(tabs)")} style={{ marginTop: 14, alignSelf: "center" }} testID="onboarding-guest">
          <Text variant="bodySemi" color={colors.brandPrimary}>
            Explore as guest
          </Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  skip: { position: "absolute", top: 54, right: 20, zIndex: 10 },
  slide: { flex: 1, alignItems: "center", justifyContent: "center", paddingHorizontal: space.xl, paddingTop: 60 },
  icon: { width: 128, height: 128, borderRadius: 40, alignItems: "center", justifyContent: "center" },
  dots: { flexDirection: "row", justifyContent: "center", gap: 8, marginVertical: 24 },
  dot: { height: 8, borderRadius: 4 },
  footer: { paddingHorizontal: space.xl, paddingBottom: space.xl },
});
