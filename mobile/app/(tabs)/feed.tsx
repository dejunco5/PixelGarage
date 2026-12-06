import React, { useCallback, useState } from "react";
import { View, StyleSheet, FlatList, Pressable, Image } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Heart, Users, MapPin } from "lucide-react-native";
import * as Haptics from "expo-haptics";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, mediaUrl } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError } from "@/src/components/notify";
import { ApiError } from "@/src/api/client";
import { useTheme, space, radius } from "@/src/theme";

export default function Feed() {
  const { colors } = useTheme();
  const router = useRouter();
  const { user, ready } = useAuth();
  const q = useApiQuery<any[]>("/feed?limit=30", { enabled: ready, key: ["/feed"] });
  const [reacted, setReacted] = useState<Record<string, { mine: boolean; count: number }>>({});

  const onRefresh = useCallback(() => q.refetch(), [q]);

  const getHeart = (item: any) => {
    const override = reacted[item.id];
    if (override) return override;
    return { mine: item.my_reaction === "heart", count: (item.reactions?.heart ?? item.hearts ?? 0) as number };
  };

  const toggleHeart = async (item: any) => {
    if (user?.is_guest || user?.is_anonymous) {
      notify("Sign in", "Create a free account to react to finds.");
      return;
    }
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
    const cur = getHeart(item);
    const optimistic = { mine: !cur.mine, count: cur.count + (cur.mine ? -1 : 1) };
    setReacted((r) => ({ ...r, [item.id]: optimistic }));
    try {
      const res = await api.post("/community/react", { target_type: "vehicle", target_id: item.id, reaction: "heart" });
      setReacted((r) => ({ ...r, [item.id]: { mine: res.my_reaction === "heart", count: res.counts?.heart ?? res.reactions?.heart ?? optimistic.count } }));
    } catch (e) {
      setReacted((r) => ({ ...r, [item.id]: cur }));
      notifyError((e as ApiError).message);
    }
  };

  const renderContent = () => {
    if (q.isLoading) return <Loading label="Loading the community feed…" />;
    if (q.isError) return <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />;
    const items = q.data || [];
    if (items.length === 0) {
      return <EmptyState icon={<Users size={44} color={colors.muted} />} title="Nothing here yet" message="Be the first to share a spotted car." actionLabel="Capture a car" onAction={() => router.push("/(tabs)/capture")} />;
    }
    return (
      <FlatList
        data={items}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        showsVerticalScrollIndicator={false}
        refreshing={q.isRefetching}
        onRefresh={onRefresh}
        renderItem={({ item }) => {
          const heart = getHeart(item);
          return (
            <View style={[styles.card, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]} testID={`feed-card-${item.id}`}>
              <Pressable
                testID={`feed-user-${item.id}`}
                onPress={() => item.user_id && router.push({ pathname: "/user/[id]", params: { id: item.user_id } })}
                style={styles.cardHead}
              >
                <View style={[styles.avatar, { backgroundColor: colors.brandSecondary }]}>
                  {item.user_picture ? (
                    <Image source={{ uri: mediaUrl(item.user_picture) }} style={styles.avatarImg} />
                  ) : (
                    <Text variant="caption" color={colors.onBrandSecondary}>
                      {(item.user_name || "?").slice(0, 1).toUpperCase()}
                    </Text>
                  )}
                </View>
                <Text variant="bodySemi" style={{ flex: 1 }} numberOfLines={1}>
                  {item.user_name || "Someone"}
                </Text>
              </Pressable>
              <View style={[styles.imgWrap, { backgroundColor: colors.surfaceTertiary }]}>
                <Image source={{ uri: mediaUrl(item.sprite_image || item.original_image) }} style={styles.img} resizeMode="cover" />
              </View>
              <View style={styles.cardFoot}>
                <View style={{ flex: 1 }}>
                  <Text variant="title">
                    {item.make} {item.model}
                  </Text>
                  <Text variant="caption" color={colors.muted}>
                    {[item.year, item.trim, item.color].filter(Boolean).join(" · ") || item.vehicle_type}
                  </Text>
                </View>
                <Pressable testID={`feed-heart-${item.id}`} onPress={() => toggleHeart(item)} hitSlop={8} style={styles.heartBtn}>
                  <Heart size={22} color={heart.mine ? colors.error : colors.muted} fill={heart.mine ? colors.error : "transparent"} />
                  <Text variant="caption" color={colors.muted}>
                    {heart.count}
                  </Text>
                </Pressable>
              </View>
            </View>
          );
        }}
      />
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Community" subtitle="Fresh finds" showAvatar />
      </View>
      <View style={styles.body}>{renderContent()}</View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  body: { flex: 1, paddingHorizontal: space.lg },
  list: { paddingBottom: 30 },
  card: { borderRadius: radius.lg, borderWidth: 1, overflow: "hidden", marginBottom: 16 },
  cardHead: { flexDirection: "row", alignItems: "center", gap: 10, padding: 12 },
  avatar: { width: 32, height: 32, borderRadius: 16, alignItems: "center", justifyContent: "center", overflow: "hidden" },
  avatarImg: { width: 32, height: 32, borderRadius: 16 },
  imgWrap: { aspectRatio: 1.3, width: "100%" },
  img: { width: "100%", height: "100%" },
  cardFoot: { flexDirection: "row", alignItems: "center", padding: 14, gap: 10 },
  heartBtn: { alignItems: "center", gap: 2 },
});
