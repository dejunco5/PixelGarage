import React, { useState } from "react";
import { View, StyleSheet, FlatList, Pressable, Image, TextInput } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Search, BookOpen, Car } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { mediaUrl } from "@/src/api/client";
import { useTheme, space, radius, fonts } from "@/src/theme";

export default function Encyclopedia() {
  const { colors } = useTheme();
  const router = useRouter();
  const [search, setSearch] = useState("");
  const q = useApiQuery<any[]>(`/encyclopedia?limit=40&q=${encodeURIComponent(search)}`, { key: ["/encyclopedia", search] });

  const body = () => {
    if (q.isLoading) return <Loading label="Loading the encyclopedia…" />;
    if (q.isError) return <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />;
    const items = q.data || [];
    if (items.length === 0) return <EmptyState icon={<BookOpen size={44} color={colors.muted} />} title="Nothing found" message={search ? "Try a different search." : "No entries yet."} />;
    return (
      <FlatList
        data={items}
        keyExtractor={(it) => it.key}
        numColumns={2}
        columnWrapperStyle={{ gap: 12 }}
        contentContainerStyle={{ paddingBottom: 30 }}
        showsVerticalScrollIndicator={false}
        renderItem={({ item }) => (
          <Pressable testID={`enc-${item.key}`} onPress={() => router.push({ pathname: "/encyclopedia/[key]", params: { key: item.key } })} style={[styles.card, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
            <View style={[styles.imgWrap, { backgroundColor: colors.surfaceTertiary }]}>
              {item.image ? <Image source={{ uri: mediaUrl(item.image) }} style={styles.img} resizeMode="cover" /> : <Car size={30} color={colors.muted} />}
            </View>
            <View style={{ padding: 10 }}>
              <Text variant="bodySemi" numberOfLines={1}>
                {item.make} {item.model}
              </Text>
              <Text variant="caption" color={colors.muted} numberOfLines={1}>
                {[item.generation, item.year_range].filter(Boolean).join(" · ") || item.vehicle_type}
              </Text>
            </View>
          </Pressable>
        )}
      />
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Encyclopedia" subtitle="Browse cars" back />
        <View style={[styles.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
          <Search size={18} color={colors.muted} />
          <TextInput testID="enc-search" value={search} onChangeText={setSearch} placeholder="Search make or model" placeholderTextColor={colors.muted} autoCapitalize="none" style={{ flex: 1, color: colors.onSurface, fontFamily: fonts.body, fontSize: 15, paddingVertical: 10 }} />
        </View>
      </View>
      <View style={styles.bodyWrap}>{body()}</View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  bodyWrap: { flex: 1, paddingHorizontal: space.lg },
  search: { flexDirection: "row", alignItems: "center", gap: 8, borderWidth: 1, borderRadius: radius.md, paddingHorizontal: 12, marginBottom: 12 },
  card: { flex: 1, borderWidth: 1, borderRadius: radius.lg, overflow: "hidden", marginBottom: 12 },
  imgWrap: { aspectRatio: 1.3, alignItems: "center", justifyContent: "center" },
  img: { width: "100%", height: "100%" },
});
