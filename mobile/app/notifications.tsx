import React from "react";
import { View, StyleSheet, FlatList, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { SafeAreaView } from "react-native-safe-area-context";
import * as Lucide from "lucide-react-native";
import { Bell, CheckCheck } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { api } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notifyError } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

function timeAgo(iso?: string): string {
  if (!iso) return "";
  const s = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

// Map a web link to a mobile route.
function routeFor(link?: string): any | null {
  if (!link) return null;
  const path = link.split("?")[0];
  if (path.startsWith("/user/")) return { pathname: "/user/[id]", params: { id: path.split("/user/")[1] } };
  if (path.startsWith("/garage/")) return { pathname: "/vehicle/[id]", params: { id: path.split("/garage/")[1] } };
  if (path === "/routes" || path.startsWith("/routes")) return "/routes";
  if (path === "/scan") return "/(tabs)/capture";
  if (path === "/profile") return "/profile";
  if (path === "/hunts") return "/hunts";
  if (path === "/events" || path.startsWith("/event")) return "/events";
  if (path === "/feed" || path === "/community") return "/(tabs)/feed";
  return null;
}

export default function Notifications() {
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();
  const { isAuthed } = useAuth();
  const q = useApiQuery<any>("/notifications?limit=40", { enabled: isAuthed, key: ["/notifications"] });

  const markAll = async () => {
    try {
      await api.post("/notifications/read-all");
      qc.invalidateQueries({ queryKey: ["/notifications"] });
      qc.invalidateQueries({ queryKey: ["/notifications/count"] });
    } catch (e: any) {
      notifyError(e.message);
    }
  };

  const openItem = async (item: any) => {
    if (!item.read) {
      api.post(`/notifications/${item.id}/read`).then(() => {
        qc.invalidateQueries({ queryKey: ["/notifications"] });
        qc.invalidateQueries({ queryKey: ["/notifications/count"] });
      }).catch(() => {});
    }
    const r = routeFor(item.link);
    if (r) router.push(r);
  };

  const body = () => {
    if (!isAuthed) return <EmptyState icon={<Bell size={44} color={colors.muted} />} title="No alerts" message="Sign in to see your notifications." actionLabel="Sign in" onAction={() => router.push("/(auth)/login")} />;
    if (q.isLoading) return <Loading />;
    if (q.isError) return <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />;
    const items = q.data?.items || [];
    if (items.length === 0) return <EmptyState icon={<Bell size={44} color={colors.muted} />} title="You're all caught up" message="New followers, reactions and hunt progress will show here." />;
    return (
      <FlatList
        data={items}
        keyExtractor={(n) => n.id}
        contentContainerStyle={{ paddingBottom: 30 }}
        showsVerticalScrollIndicator={false}
        refreshing={q.isRefetching}
        onRefresh={() => q.refetch()}
        renderItem={({ item }) => {
          const Icon = (Lucide as any)[item.icon] || Bell;
          return (
            <Pressable testID={`notif-${item.id}`} onPress={() => openItem(item)} style={[styles.row, { backgroundColor: item.read ? colors.surfaceSecondary : colors.surfaceTertiary, borderColor: colors.border }]}>
              <View style={[styles.icon, { backgroundColor: item.read ? colors.surfaceTertiary : colors.brandPrimary }]}>
                <Icon size={20} color={item.read ? colors.muted : colors.onBrandPrimary} />
              </View>
              <View style={{ flex: 1 }}>
                <Text variant="bodySemi" numberOfLines={2}>
                  {item.title}
                </Text>
                {item.body ? (
                  <Text variant="caption" color={colors.muted} numberOfLines={2}>
                    {item.body}
                  </Text>
                ) : null}
                <Text variant="caption" color={colors.muted} style={{ fontSize: 11, marginTop: 2 }}>
                  {timeAgo(item.created_at)}
                </Text>
              </View>
              {!item.read ? <View style={[styles.unreadDot, { backgroundColor: colors.brandPrimary }]} /> : null}
            </Pressable>
          );
        }}
      />
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader
          title="Notifications"
          back
          right={
            isAuthed && (q.data?.unread || 0) > 0 ? (
              <Pressable testID="notif-mark-all" onPress={markAll} hitSlop={8} style={styles.markAll}>
                <CheckCheck size={18} color={colors.brandPrimary} />
                <Text variant="caption" color={colors.brandPrimary} style={{ marginLeft: 4 }}>
                  Mark all
                </Text>
              </Pressable>
            ) : undefined
          }
        />
      </View>
      <View style={styles.bodyWrap}>{body()}</View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  bodyWrap: { flex: 1, paddingHorizontal: space.lg },
  row: { flexDirection: "row", alignItems: "center", gap: 12, borderWidth: 1, borderRadius: radius.md, padding: 14, marginBottom: 10 },
  icon: { width: 42, height: 42, borderRadius: 21, alignItems: "center", justifyContent: "center" },
  unreadDot: { width: 10, height: 10, borderRadius: 5 },
  markAll: { flexDirection: "row", alignItems: "center" },
});
