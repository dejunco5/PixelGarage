import React, { useCallback } from "react";
import { View, StyleSheet, Pressable, Image } from "react-native";
import { useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { Camera, Warehouse, Route as RouteIcon, Trophy, Check, Sparkles, ChevronRight, Compass, Bell, RefreshCw } from "lucide-react-native";
import { Screen, Loading } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { useApiQuery } from "@/src/hooks/useApi";
import { useAuth } from "@/src/auth/AuthContext";
import { mediaUrl, api } from "@/src/api/client";
import { notify } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

export default function Home() {
  const { colors } = useTheme();
  const router = useRouter();
  const { user, isAuthed, ready } = useAuth();
  const qc = useQueryClient();

  const garage = useApiQuery<any[]>("/garage", { enabled: ready && !user?.is_anonymous });
  const routeCount = useApiQuery<{ count: number }>("/routes/count", { enabled: isAuthed });
  const quests = useApiQuery<any>("/quests/today", { enabled: isAuthed });
  const notifCount = useApiQuery<{ unread: number }>("/notifications/count", { enabled: isAuthed, key: ["/notifications/count"] });

  const onRefresh = useCallback(() => {
    qc.invalidateQueries();
  }, [qc]);

  const greeting = (() => {
    const h = new Date().getHours();
    if (h < 12) return "Good morning";
    if (h < 18) return "Good afternoon";
    return "Good evening";
  })();

  const vehicles = garage.data || [];
  const questsDone = (quests.data?.quests || []).filter((q: any) => q.done).length;
  const questsTotal = (quests.data?.quests || []).length;
  const rerollUsed = !!quests.data?.reroll_used;

  const reroll = async (cat: string) => {
    try {
      await api.post("/quests/reroll", { cat });
      qc.invalidateQueries({ queryKey: ["/quests/today"] });
    } catch (e: any) {
      notify("Can't reroll", e?.message);
    }
  };

  return (
    <Screen scroll refreshing={garage.isRefetching} onRefresh={onRefresh}>
      <AppHeader
        title={user?.name || "Driver"}
        subtitle={greeting}
        showAvatar
        right={
          <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
            {isAuthed ? (
              <Pressable testID="home-notifications" onPress={() => router.push("/notifications")} hitSlop={8} style={[styles.discoverBtn, { backgroundColor: colors.surfaceTertiary }]}>
                <Bell size={20} color={colors.onSurface} />
                {(notifCount.data?.unread || 0) > 0 ? (
                  <View style={[styles.badge, { backgroundColor: colors.error, borderColor: colors.surface }]}>
                    <Text variant="caption" color={colors.onError} style={{ fontSize: 10, lineHeight: 13 }}>
                      {notifCount.data!.unread > 9 ? "9+" : notifCount.data!.unread}
                    </Text>
                  </View>
                ) : null}
              </Pressable>
            ) : null}
            <Pressable testID="home-discover" onPress={() => router.push("/discover")} hitSlop={8} style={[styles.discoverBtn, { backgroundColor: colors.surfaceTertiary }]}>
              <Compass size={22} color={colors.onSurface} />
            </Pressable>
          </View>
        }
      />

      {/* Hero capture CTA */}
      <Pressable testID="home-scan-cta" onPress={() => router.push("/(tabs)/capture")}>
        <View style={[styles.hero, { backgroundColor: colors.brandPrimary }]}>
          <View style={{ flex: 1 }}>
            <Text variant="eyebrow" color={colors.onBrandPrimary}>
              Spotted a car?
            </Text>
            <Text variant="h2" color={colors.onBrandPrimary} style={{ marginTop: 2 }}>
              Capture it
            </Text>
            <Text variant="caption" color={colors.onBrandPrimary} style={{ opacity: 0.9, marginTop: 4 }}>
              Snap a photo and add it to your garage
            </Text>
          </View>
          <View style={[styles.heroIcon, { backgroundColor: "rgba(255,255,255,0.22)" }]}>
            <Camera size={30} color={colors.onBrandPrimary} strokeWidth={2.4} />
          </View>
        </View>
      </Pressable>

      {/* Stats */}
      <View style={styles.statsRow}>
        <StatCard icon={<Warehouse size={20} color={colors.brandPrimary} />} label="Vehicles" value={garage.isLoading ? "—" : String(vehicles.length)} onPress={() => router.push("/(tabs)/garage")} testID="stat-vehicles" />
        <StatCard icon={<RouteIcon size={20} color={colors.brandSecondary} />} label="Drives" value={isAuthed ? String(routeCount.data?.count ?? "—") : "—"} onPress={() => router.push("/routes")} testID="stat-drives" />
        <StatCard icon={<Trophy size={20} color={colors.brandTertiary} />} label="Quests" value={isAuthed ? `${questsDone}/${questsTotal || 0}` : "—"} testID="stat-quests" />
      </View>

      {/* Guest prompt */}
      {!isAuthed && ready ? (
        <Card style={{ marginTop: space.lg }} testID="home-guest-card">
          <View style={styles.rowCenter}>
            <Sparkles size={22} color={colors.brandPrimary} />
            <Text variant="h3" style={{ marginLeft: 8 }}>
              Start your garage
            </Text>
          </View>
          <Text variant="body" color={colors.muted} style={{ marginTop: 6, marginBottom: 14 }}>
            Create a free account to save the cars you spot, track drives and earn badges.
          </Text>
          <Button title="Create account" onPress={() => router.push("/(auth)/register")} testID="home-register" />
          <View style={{ height: 10 }} />
          <Button title="Sign in" variant="outline" onPress={() => router.push("/(auth)/login")} testID="home-login" />
        </Card>
      ) : null}

      {/* Today's quests */}
      {isAuthed ? (
        <View style={{ marginTop: space.xl }}>
          <View style={styles.sectionHead}>
            <Text variant="eyebrow" color={colors.onSurfaceTertiary}>
              Today's quests
            </Text>
          </View>
          {quests.isLoading ? (
            <Loading />
          ) : (
            <Card>
              {(quests.data?.quests || []).map((q: any, i: number) => (
                <View key={q.id || i} style={[styles.questRow, i > 0 && { borderTopColor: colors.divider, borderTopWidth: 1 }]}>
                  <View style={[styles.questCheck, { backgroundColor: q.done ? colors.success : colors.surfaceTertiary }]}>
                    {q.done ? <Check size={14} color={colors.onSuccess} strokeWidth={3} /> : null}
                  </View>
                  <View style={{ flex: 1 }}>
                    <Text variant="eyebrow" color={colors.brandPrimary} style={{ fontSize: 12 }}>
                      {q.cat === "scan" ? "Scan quest" : "Route quest"}
                    </Text>
                    <Text variant="bodySemi" style={q.done ? { textDecorationLine: "line-through", color: colors.muted } : undefined}>
                      {q.text || q.title || q.label || "Quest"}
                    </Text>
                  </View>
                  {!q.done && !rerollUsed ? (
                    <Pressable testID={`quest-reroll-${q.cat}`} onPress={() => reroll(q.cat)} hitSlop={8} style={styles.rerollBtn}>
                      <RefreshCw size={16} color={colors.muted} />
                    </Pressable>
                  ) : null}
                </View>
              ))}
              {(quests.data?.quests || []).length === 0 ? (
                <Text variant="body" color={colors.muted}>
                  No quests right now — check back soon.
                </Text>
              ) : null}
            </Card>
          )}
        </View>
      ) : null}

      {/* Recent vehicles */}
      {vehicles.length > 0 ? (
        <View style={{ marginTop: space.xl }}>
          <Pressable style={styles.sectionHead} onPress={() => router.push("/(tabs)/garage")}>
            <Text variant="eyebrow" color={colors.onSurfaceTertiary}>
              Recent in your garage
            </Text>
            <ChevronRight size={18} color={colors.muted} />
          </Pressable>
          <View style={styles.recentRow}>
            {vehicles.slice(0, 3).map((v: any) => (
              <Pressable key={v.id} style={styles.recentItem} onPress={() => router.push({ pathname: "/vehicle/[id]", params: { id: v.id } })}>
                <View style={[styles.recentImgWrap, { backgroundColor: colors.surfaceTertiary }]}>
                  <Image source={{ uri: mediaUrl(v.sprite_image || v.original_image) }} style={styles.recentImg} resizeMode="cover" />
                </View>
                <Text variant="caption" numberOfLines={1} style={{ marginTop: 4 }}>
                  {v.make} {v.model}
                </Text>
              </Pressable>
            ))}
          </View>
        </View>
      ) : null}
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function StatCard({ icon, label, value, onPress, testID }: { icon: React.ReactNode; label: string; value: string; onPress?: () => void; testID?: string }) {
  const { colors } = useTheme();
  return (
    <Pressable style={{ flex: 1 }} onPress={onPress} disabled={!onPress} testID={testID}>
      <View style={[styles.stat, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
        {icon}
        <Text variant="h2" style={{ marginTop: 6 }}>
          {value}
        </Text>
        <Text variant="caption" color={colors.muted}>
          {label}
        </Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  hero: {
    flexDirection: "row",
    alignItems: "center",
    borderRadius: radius.xl,
    padding: 20,
    marginTop: 6,
  },
  heroIcon: { width: 60, height: 60, borderRadius: 18, alignItems: "center", justifyContent: "center" },
  discoverBtn: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
  badge: { position: "absolute", top: -3, right: -3, minWidth: 18, height: 18, borderRadius: 9, borderWidth: 1.5, alignItems: "center", justifyContent: "center", paddingHorizontal: 3 },
  statsRow: { flexDirection: "row", gap: 10, marginTop: space.lg },
  stat: { flex: 1, borderWidth: 1, borderRadius: radius.lg, padding: 14, alignItems: "center" },
  rowCenter: { flexDirection: "row", alignItems: "center" },
  sectionHead: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 10 },
  questRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  rerollBtn: { width: 34, height: 34, borderRadius: 17, alignItems: "center", justifyContent: "center" },
  questCheck: { width: 26, height: 26, borderRadius: 13, alignItems: "center", justifyContent: "center" },
  recentRow: { flexDirection: "row", gap: 10 },
  recentItem: { flex: 1 },
  recentImgWrap: { aspectRatio: 1, borderRadius: radius.md, overflow: "hidden" },
  recentImg: { width: "100%", height: "100%" },
});
