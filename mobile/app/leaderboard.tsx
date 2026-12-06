import React, { useState } from "react";
import { View, StyleSheet, FlatList, Pressable, Image, ScrollView } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Trophy, Medal } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { mediaUrl } from "@/src/api/client";
import { useTheme, space, radius } from "@/src/theme";

const BOARDS: { key: string; label: string; unit: string }[] = [
  { key: "collectors", label: "Collectors", unit: "cars" },
  { key: "explorers", label: "Explorers", unit: "mi" },
  { key: "spotters", label: "Spotters", unit: "places" },
  { key: "diverse", label: "Variety", unit: "makes" },
  { key: "badges", label: "Badges", unit: "badges" },
  { key: "quests", label: "Quests", unit: "done" },
];

export default function Leaderboard() {
  const { colors } = useTheme();
  const router = useRouter();
  const [board, setBoard] = useState("collectors");
  const q = useApiQuery<any>("/community/leaderboards", { key: ["/community/leaderboards"] });

  const current = BOARDS.find((b) => b.key === board)!;
  const rows: any[] = q.data?.[board] || [];
  const myRank = q.data?.me?.[board];

  const medal = (i: number) => (i === 0 ? "#F6CE8C" : i === 1 ? "#C9C2B6" : i === 2 ? "#D9A066" : null);

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Leaderboards" subtitle="Top collectors" back />
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.tabs}>
          {BOARDS.map((b) => (
            <Pressable key={b.key} testID={`lb-${b.key}`} onPress={() => setBoard(b.key)} style={[styles.chip, { backgroundColor: board === b.key ? colors.brandPrimary : colors.surfaceTertiary, borderColor: board === b.key ? colors.brandPrimary : colors.border }]}>
              <Text variant="caption" color={board === b.key ? colors.onBrandPrimary : colors.onSurfaceTertiary} style={{ fontSize: 13 }}>
                {b.label}
              </Text>
            </Pressable>
          ))}
        </ScrollView>
      </View>
      <View style={styles.body}>
        {q.isLoading ? (
          <Loading />
        ) : q.isError ? (
          <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />
        ) : rows.length === 0 ? (
          <EmptyState icon={<Trophy size={44} color={colors.muted} />} title="No rankings yet" message="Be the first to climb this board!" />
        ) : (
          <FlatList
            data={rows}
            keyExtractor={(r, i) => r.user_id || String(i)}
            contentContainerStyle={{ paddingBottom: 30 }}
            showsVerticalScrollIndicator={false}
            ListHeaderComponent={
              myRank ? (
                <View style={[styles.myRank, { backgroundColor: colors.surfaceSecondary, borderColor: colors.brandPrimary }]}>
                  <Text variant="bodySemi" color={colors.brandPrimary}>
                    Your rank: #{myRank.rank ?? myRank}
                  </Text>
                </View>
              ) : null
            }
            renderItem={({ item, index }) => (
              <Pressable testID={`lb-row-${index}`} onPress={() => item.user_id && router.push({ pathname: "/user/[id]", params: { id: item.user_id } })} style={[styles.row, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
                <View style={[styles.rank, { backgroundColor: medal(index) || colors.surfaceTertiary }]}>
                  {index < 3 ? <Medal size={16} color="#2C2321" /> : <Text variant="bodyBold" color={colors.muted}>{index + 1}</Text>}
                </View>
                {item.picture ? (
                  <Image source={{ uri: mediaUrl(item.picture) }} style={styles.avatar} />
                ) : (
                  <View style={[styles.avatar, { backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center" }]}>
                    <Text variant="caption" color={colors.onBrandSecondary}>{(item.name || "?").slice(0, 1).toUpperCase()}</Text>
                  </View>
                )}
                <Text variant="bodySemi" style={{ flex: 1 }} numberOfLines={1}>
                  {item.name}
                </Text>
                <Text variant="bodyBold" color={colors.brandPrimary}>
                  {item.value} <Text variant="caption" color={colors.muted}>{current.unit}</Text>
                </Text>
              </Pressable>
            )}
          />
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  tabs: { gap: 8, paddingBottom: 12, paddingRight: 8 },
  chip: { paddingHorizontal: 16, paddingVertical: 9, borderRadius: radius.pill, borderWidth: 1 },
  body: { flex: 1, paddingHorizontal: space.lg },
  myRank: { borderWidth: 1.5, borderRadius: radius.md, padding: 12, marginBottom: 12, alignItems: "center" },
  row: { flexDirection: "row", alignItems: "center", gap: 12, borderWidth: 1, borderRadius: radius.md, padding: 12, marginBottom: 10 },
  rank: { width: 32, height: 32, borderRadius: 16, alignItems: "center", justifyContent: "center" },
  avatar: { width: 36, height: 36, borderRadius: 18 },
});
