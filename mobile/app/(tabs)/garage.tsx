import React, { useCallback, useState, useRef } from "react";
import { View, StyleSheet, FlatList, Pressable, Image } from "react-native";
import { useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { SafeAreaView } from "react-native-safe-area-context";
import { Warehouse, Car, Star, Share2 } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState, ErrorState } from "@/src/components/Screen";
import { CollageCard, OffscreenCapture } from "@/src/components/ShareCard";
import { shareViewRef } from "@/src/utils/share";
import { useApiQuery } from "@/src/hooks/useApi";
import { useAuth } from "@/src/auth/AuthContext";
import { mediaUrl } from "@/src/api/client";
import { useTheme, space, radius } from "@/src/theme";

type Filter = "all" | "owned";

export default function Garage() {
  const { colors } = useTheme();
  const router = useRouter();
  const { user, ready } = useAuth();
  const qc = useQueryClient();
  const [filter, setFilter] = useState<Filter>("all");

  const canFetch = ready && !user?.is_anonymous;
  const q = useApiQuery<any[]>("/garage", { enabled: canFetch });
  const collageRef = useRef<any>(null);

  const onRefresh = useCallback(() => qc.invalidateQueries({ queryKey: ["/garage"] }), [qc]);

  const all = q.data || [];
  const items = filter === "owned" ? all.filter((v) => v.owned) : all;

  const onShareCollection = () => {
    setTimeout(() => shareViewRef(collageRef, "My PixelGarage collection"), 450);
  };

  const renderContent = () => {
    if (!canFetch) {
      return (
        <EmptyState
          icon={<Warehouse size={44} color={colors.muted} />}
          title="Your garage awaits"
          message="Sign in to start collecting the cars you spot."
          actionLabel="Sign in"
          onAction={() => router.push("/(auth)/login")}
        />
      );
    }
    if (q.isLoading) return <Loading label="Loading your garage…" />;
    if (q.isError) return <ErrorState message={q.error?.message} onRetry={() => q.refetch()} />;
    if (all.length === 0) {
      return (
        <EmptyState
          icon={<Car size={44} color={colors.muted} />}
          title="No vehicles yet"
          message="Capture your first car to start your collection."
          actionLabel="Capture a car"
          onAction={() => router.push("/(tabs)/capture")}
        />
      );
    }
    return (
      <FlatList
        data={items}
        keyExtractor={(item) => item.id}
        numColumns={2}
        columnWrapperStyle={styles.col}
        contentContainerStyle={styles.list}
        showsVerticalScrollIndicator={false}
        refreshing={q.isRefetching}
        onRefresh={onRefresh}
        ListHeaderComponent={
          <View style={styles.filterRow}>
            <FilterChip label={`All (${all.length})`} active={filter === "all"} onPress={() => setFilter("all")} testID="garage-filter-all" />
            <FilterChip label={`Owned (${all.filter((v) => v.owned).length})`} active={filter === "owned"} onPress={() => setFilter("owned")} testID="garage-filter-owned" />
          </View>
        }
        renderItem={({ item }) => <VehicleCard item={item} onPress={() => router.push({ pathname: "/vehicle/[id]", params: { id: item.id } })} />}
      />
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader
          title="My Garage"
          subtitle="Your collection"
          showAvatar
          right={
            canFetch && all.length > 0 ? (
              <Pressable testID="garage-share" onPress={onShareCollection} hitSlop={8} style={[styles.shareBtn, { backgroundColor: colors.surfaceTertiary }]}>
                <Share2 size={20} color={colors.onSurface} />
              </Pressable>
            ) : undefined
          }
        />
      </View>
      <View style={styles.body}>{renderContent()}</View>
      <OffscreenCapture>
        <CollageCard ref={collageRef} vehicles={all} name={user?.name} total={all.length} />
      </OffscreenCapture>
    </SafeAreaView>
  );
}

function FilterChip({ label, active, onPress, testID }: { label: string; active: boolean; onPress: () => void; testID?: string }) {
  const { colors } = useTheme();
  return (
    <Pressable
      testID={testID}
      onPress={onPress}
      style={[styles.chip, { backgroundColor: active ? colors.brandPrimary : colors.surfaceTertiary, borderColor: active ? colors.brandPrimary : colors.border }]}
    >
      <Text variant="caption" color={active ? colors.onBrandPrimary : colors.onSurfaceTertiary} style={{ fontSize: 13 }}>
        {label}
      </Text>
    </Pressable>
  );
}

function VehicleCard({ item, onPress }: { item: any; onPress: () => void }) {
  const { colors } = useTheme();
  return (
    <Pressable style={{ flex: 1 }} onPress={onPress} testID={`garage-card-${item.id}`}>
      <View style={[styles.card, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
        <View style={[styles.imgWrap, { backgroundColor: colors.surfaceTertiary }]}>
          <Image source={{ uri: mediaUrl(item.sprite_image || item.original_image) }} style={styles.img} resizeMode="cover" />
          {item.owned ? (
            <View style={[styles.ownedBadge, { backgroundColor: colors.brandTertiary }]}>
              <Star size={12} color={colors.onBrandTertiary} fill={colors.onBrandTertiary} />
            </View>
          ) : null}
        </View>
        <View style={{ padding: 10 }}>
          <Text variant="bodySemi" numberOfLines={1}>
            {item.make} {item.model}
          </Text>
          <Text variant="caption" color={colors.muted} numberOfLines={1}>
            {[item.year, item.trim].filter(Boolean).join(" · ") || item.vehicle_type || "Vehicle"}
          </Text>
        </View>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  body: { flex: 1, paddingHorizontal: space.lg },
  list: { paddingBottom: 30 },
  col: { gap: 12 },
  filterRow: { flexDirection: "row", gap: 8, marginBottom: 14 },
  chip: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: radius.pill, borderWidth: 1 },
  card: { borderRadius: radius.lg, borderWidth: 1, overflow: "hidden", marginBottom: 12 },
  imgWrap: { aspectRatio: 1.1, width: "100%" },
  img: { width: "100%", height: "100%" },
  ownedBadge: { position: "absolute", top: 8, right: 8, width: 24, height: 24, borderRadius: 12, alignItems: "center", justifyContent: "center" },
  shareBtn: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
});
