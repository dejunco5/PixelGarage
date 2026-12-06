import React, { useState } from "react";
import { View, StyleSheet, FlatList, Pressable, Image } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Users, UserPlus, UserCheck } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, mediaUrl } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { useTheme, space, radius } from "@/src/theme";

export default function Connections() {
  const { colors } = useTheme();
  const router = useRouter();
  const { isAuthed } = useAuth();
  const { userId, tab } = useLocalSearchParams<{ userId: string; tab?: string }>();
  const [active, setActive] = useState<"followers" | "following">(tab === "following" ? "following" : "followers");
  const [overrides, setOverrides] = useState<Record<string, boolean>>({});

  const q = useApiQuery<any[]>(`/users/${userId}/${active}`, { key: ["/connections", userId, active] });

  const toggle = async (id: string, currentlyFollowing: boolean) => {
    setOverrides((o) => ({ ...o, [id]: !currentlyFollowing }));
    try {
      await api.post(`/users/${id}/${currentlyFollowing ? "unfollow" : "follow"}`);
    } catch {
      setOverrides((o) => ({ ...o, [id]: currentlyFollowing }));
    }
  };

  const Tab = ({ id, label }: { id: "followers" | "following"; label: string }) => (
    <Pressable testID={`conn-${id}`} onPress={() => setActive(id)} style={[styles.tab, { borderBottomColor: active === id ? colors.brandPrimary : "transparent" }]}>
      <Text variant="bodySemi" color={active === id ? colors.brandPrimary : colors.muted}>
        {label}
      </Text>
    </Pressable>
  );

  const people = q.data || [];

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Connections" back />
        <View style={[styles.tabs, { borderBottomColor: colors.border }]}>
          <Tab id="followers" label="Followers" />
          <Tab id="following" label="Following" />
        </View>
      </View>
      <View style={styles.body}>
        {q.isLoading ? (
          <Loading />
        ) : q.isError ? (
          <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />
        ) : people.length === 0 ? (
          <EmptyState icon={<Users size={44} color={colors.muted} />} title={active === "followers" ? "No followers yet" : "Not following anyone"} />
        ) : (
          <FlatList
            data={people}
            keyExtractor={(p) => p.user_id}
            contentContainerStyle={{ paddingBottom: 30, paddingTop: 8 }}
            showsVerticalScrollIndicator={false}
            renderItem={({ item }) => {
              const following = overrides[item.user_id] ?? item.is_following;
              return (
                <View style={[styles.row, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
                  <Pressable style={styles.person} onPress={() => router.push({ pathname: "/user/[id]", params: { id: item.user_id } })}>
                    {item.picture ? (
                      <Image source={{ uri: mediaUrl(item.picture) }} style={styles.avatar} />
                    ) : (
                      <View style={[styles.avatar, { backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center" }]}>
                        <Text variant="caption" color={colors.onBrandSecondary}>{(item.name || "?").slice(0, 1).toUpperCase()}</Text>
                      </View>
                    )}
                    <Text variant="bodySemi" numberOfLines={1} style={{ flex: 1 }}>
                      {item.name}
                    </Text>
                  </Pressable>
                  {isAuthed && !item.is_me ? (
                    <Pressable testID={`follow-${item.user_id}`} onPress={() => toggle(item.user_id, following)} style={[styles.followBtn, { backgroundColor: following ? colors.surfaceTertiary : colors.brandPrimary, borderColor: following ? colors.border : colors.brandPrimary }]}>
                      {following ? <UserCheck size={15} color={colors.onSurface} /> : <UserPlus size={15} color={colors.onBrandPrimary} />}
                      <Text variant="caption" color={following ? colors.onSurface : colors.onBrandPrimary} style={{ fontSize: 12, marginLeft: 4 }}>
                        {following ? "Following" : "Follow"}
                      </Text>
                    </Pressable>
                  ) : null}
                </View>
              );
            }}
          />
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  tabs: { flexDirection: "row", gap: 20, borderBottomWidth: 1 },
  tab: { paddingVertical: 12, borderBottomWidth: 2 },
  body: { flex: 1, paddingHorizontal: space.lg },
  row: { flexDirection: "row", alignItems: "center", borderWidth: 1, borderRadius: radius.md, padding: 12, marginBottom: 10 },
  person: { flexDirection: "row", alignItems: "center", gap: 12, flex: 1 },
  avatar: { width: 40, height: 40, borderRadius: 20 },
  followBtn: { flexDirection: "row", alignItems: "center", borderWidth: 1, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 7 },
});
