import React, { useCallback } from "react";
import { View, StyleSheet, FlatList, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Route as RouteIcon, Plus, ChevronRight } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { useAuth } from "@/src/auth/AuthContext";
import { formatDistance } from "@/src/utils/geo";
import { useTheme, space, radius } from "@/src/theme";

export default function RoutesList() {
  const { colors } = useTheme();
  const router = useRouter();
  const { isAuthed } = useAuth();
  const q = useApiQuery<any[]>("/routes", { enabled: isAuthed, key: ["/routes-list"] });

  const onRefresh = useCallback(() => q.refetch(), [q]);

  const body = () => {
    if (!isAuthed) return <EmptyState icon={<RouteIcon size={44} color={colors.muted} />} title="Track your drives" message="Sign in to record the drives where you spot cars." actionLabel="Sign in" onAction={() => router.push("/(auth)/login")} />;
    if (q.isLoading) return <Loading label="Loading your drives…" />;
    if (q.isError) return <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />;
    const routes = q.data || [];
    if (routes.length === 0) return <EmptyState icon={<RouteIcon size={44} color={colors.muted} />} title="No drives yet" message="Record your first drive to see it here." actionLabel="Record a drive" onAction={() => router.push("/routes/record")} />;
    return (
      <FlatList
        data={routes}
        keyExtractor={(r) => r.id}
        contentContainerStyle={{ paddingBottom: 30 }}
        refreshing={q.isRefetching}
        onRefresh={onRefresh}
        showsVerticalScrollIndicator={false}
        renderItem={({ item }) => (
          <Pressable testID={`route-${item.id}`} onPress={() => router.push({ pathname: "/route/[id]", params: { id: item.id } })} style={[styles.row, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
            <View style={[styles.icon, { backgroundColor: colors.brandSecondary }]}>
              <RouteIcon size={20} color={colors.onBrandSecondary} />
            </View>
            <View style={{ flex: 1 }}>
              <Text variant="bodySemi" numberOfLines={1}>
                {item.name || "Drive"}
              </Text>
              <Text variant="caption" color={colors.muted}>
                {formatDistance(item.distance_km || 0)}
                {item.driven_at ? ` · ${new Date(item.driven_at).toLocaleDateString()}` : ""}
              </Text>
            </View>
            <ChevronRight size={18} color={colors.muted} />
          </Pressable>
        )}
      />
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="My Drives" subtitle="Routes" back />
      </View>
      <View style={styles.bodyWrap}>{body()}</View>
      {isAuthed ? (
        <View style={styles.fab}>
          <Button title="Record a drive" icon={<Plus size={20} color={colors.onBrandPrimary} />} onPress={() => router.push("/routes/record")} testID="record-drive-btn" />
        </View>
      ) : null}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  bodyWrap: { flex: 1, paddingHorizontal: space.lg },
  row: { flexDirection: "row", alignItems: "center", gap: 12, borderWidth: 1, borderRadius: radius.md, padding: 14, marginBottom: 10 },
  icon: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
  fab: { padding: space.lg, paddingTop: 8 },
});
