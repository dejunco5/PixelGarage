import React from "react";
import { View, StyleSheet, FlatList, Pressable, Image } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { CalendarDays, MapPin, Users } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { mediaUrl } from "@/src/api/client";
import { useTheme, space, radius } from "@/src/theme";

function fmtDate(iso?: string) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
  } catch {
    return "";
  }
}

export default function Events() {
  const { colors } = useTheme();
  const router = useRouter();
  const q = useApiQuery<{ events: any[] }>("/events?limit=60", { key: ["/events"] });

  const body = () => {
    if (q.isLoading) return <Loading label="Loading events…" />;
    if (q.isError) return <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />;
    const events = q.data?.events || [];
    if (events.length === 0) return <EmptyState icon={<CalendarDays size={44} color={colors.muted} />} title="No events yet" message="Check back soon for meets and shows." />;
    return (
      <FlatList
        data={events}
        keyExtractor={(e) => e.id}
        contentContainerStyle={{ paddingBottom: 30 }}
        showsVerticalScrollIndicator={false}
        refreshing={q.isRefetching}
        onRefresh={() => q.refetch()}
        renderItem={({ item }) => (
          <Pressable testID={`event-${item.id}`} onPress={() => router.push({ pathname: "/event/[id]", params: { id: item.id } })} style={[styles.card, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
            {item.cover_image ? (
              <Image source={{ uri: mediaUrl(item.cover_image) }} style={styles.cover} resizeMode="cover" />
            ) : (
              <View style={[styles.cover, { backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center" }]}>
                <CalendarDays size={32} color={colors.onBrandSecondary} />
              </View>
            )}
            <View style={{ padding: 14 }}>
              <View style={[styles.typeTag, { backgroundColor: colors.brandTertiary }]}>
                <Text variant="caption" color={colors.onBrandTertiary} style={{ fontSize: 11 }}>
                  {item.type}
                </Text>
              </View>
              <Text variant="title" style={{ marginTop: 8 }} numberOfLines={2}>
                {item.title}
              </Text>
              <View style={styles.metaRow}>
                <CalendarDays size={14} color={colors.muted} />
                <Text variant="caption" color={colors.muted}>
                  {fmtDate(item.next_start_at || item.start_at)}
                </Text>
              </View>
              {item.location?.name ? (
                <View style={styles.metaRow}>
                  <MapPin size={14} color={colors.muted} />
                  <Text variant="caption" color={colors.muted} numberOfLines={1}>
                    {item.location.name}
                  </Text>
                </View>
              ) : null}
              <View style={styles.metaRow}>
                <Users size={14} color={colors.muted} />
                <Text variant="caption" color={colors.muted}>
                  {item.interested_count || 0} interested
                </Text>
              </View>
            </View>
          </Pressable>
        )}
      />
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Events" subtitle="Meets & shows" back />
      </View>
      <View style={styles.bodyWrap}>{body()}</View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  bodyWrap: { flex: 1, paddingHorizontal: space.lg },
  card: { borderWidth: 1, borderRadius: radius.lg, overflow: "hidden", marginBottom: 14 },
  cover: { width: "100%", height: 150 },
  typeTag: { alignSelf: "flex-start", paddingHorizontal: 10, paddingVertical: 4, borderRadius: radius.pill },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: 6 },
});
