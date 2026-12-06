import React, { useState } from "react";
import { View, StyleSheet, Image, Pressable } from "react-native";
import { useLocalSearchParams } from "expo-router";
import { useRouter } from "expo-router";
import { UserPlus, UserCheck, Lock, ShieldCheck, Award } from "lucide-react-native";
import { Screen, Loading, ErrorState } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, mediaUrl, ApiError } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

export default function PublicProfile() {
  const { colors } = useTheme();
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user, isAuthed } = useAuth();
  const q = useApiQuery<any>(`/users/${id}/public`, { key: ["/user", id] });
  const [follow, setFollow] = useState<{ is_following?: boolean; followers_count?: number } | null>(null);
  const [busy, setBusy] = useState(false);

  const p = q.data;
  const isMe = user?.user_id === id;
  const following = follow?.is_following ?? p?.is_following;
  const followers = follow?.followers_count ?? p?.followers_count;

  const toggleFollow = async () => {
    if (!isAuthed) {
      notify("Sign in", "Create a free account to follow other collectors.");
      return;
    }
    setBusy(true);
    const next = !following;
    setFollow({ is_following: next, followers_count: (followers || 0) + (next ? 1 : -1) });
    try {
      await api.post(`/users/${id}/${next ? "follow" : "unfollow"}`);
    } catch (e) {
      setFollow({ is_following: !next, followers_count: followers });
      notifyError((e as ApiError).message);
    } finally {
      setBusy(false);
    }
  };

  if (q.isLoading) return <Screen><AppHeader title="Profile" back /><Loading /></Screen>;
  if (q.isError || !p) return <Screen><AppHeader title="Profile" back /><ErrorState message={q.error?.message} onRetry={() => q.refetch()} /></Screen>;

  if (p.is_private) {
    return (
      <Screen scroll>
        <AppHeader title={p.name || "Collector"} back />
        <Card style={{ marginTop: space.lg, alignItems: "center", paddingVertical: 30 }}>
          <Lock size={40} color={colors.muted} />
          <Text variant="h3" style={{ marginTop: 12 }}>
            This garage is private
          </Text>
          <Text variant="body" color={colors.muted} style={{ marginTop: 6, textAlign: "center" }}>
            {p.name} keeps their collection to themselves.
          </Text>
        </Card>
      </Screen>
    );
  }

  const owned: any[] = p.owned_vehicles || [];

  return (
    <Screen scroll>
      <AppHeader title={p.name || "Collector"} back />
      <Card style={{ marginTop: space.md, alignItems: "center" }}>
        {p.picture ? (
          <Image source={{ uri: mediaUrl(p.picture) }} style={styles.avatarImg} />
        ) : (
          <View style={[styles.avatar, { backgroundColor: colors.brandPrimary }]}>
            <Text variant="h2" color={colors.onBrandPrimary}>
              {(p.name || "?").slice(0, 1).toUpperCase()}
            </Text>
          </View>
        )}
        <Text variant="h2" style={{ marginTop: 12 }}>
          {p.name}
        </Text>
        {p.is_admin ? (
          <View style={[styles.tag, { backgroundColor: colors.brandTertiary }]}>
            <ShieldCheck size={13} color={colors.onBrandTertiary} />
            <Text variant="caption" color={colors.onBrandTertiary} style={{ fontSize: 12 }}>
              {p.is_owner ? "Owner" : "Admin"}
            </Text>
          </View>
        ) : null}
        {p.bio ? (
          <Text variant="body" color={colors.muted} style={{ marginTop: 8, textAlign: "center" }}>
            {p.bio}
          </Text>
        ) : null}

        <View style={styles.statRow}>
          <MiniStat value={p.total_collected} label="Cars" />
          <MiniStat value={p.routes_logged} label="Drives" />
          <MiniStat value={followers} label="Followers" onPress={() => router.push({ pathname: "/connections", params: { userId: id, tab: "followers" } })} />
          <MiniStat value={p.following_count} label="Following" onPress={() => router.push({ pathname: "/connections", params: { userId: id, tab: "following" } })} />
        </View>

        {!isMe ? (
          <View style={{ alignSelf: "stretch", marginTop: 16 }}>
            <Button
              title={following ? "Following" : "Follow"}
              variant={following ? "outline" : "primary"}
              icon={following ? <UserCheck size={18} color={colors.onSurface} /> : <UserPlus size={18} color={colors.onBrandPrimary} />}
              onPress={toggleFollow}
              loading={busy}
              testID="follow-btn"
            />
          </View>
        ) : null}
      </Card>

      {p.dream_ride || p.dream_car ? (
        <Card style={{ marginTop: space.md }}>
          <Text variant="eyebrow" color={colors.brandPrimary}>
            Dream ride
          </Text>
          <Text variant="bodySemi" style={{ marginTop: 4 }}>
            {p.dream_ride || p.dream_car}
          </Text>
        </Card>
      ) : null}

      {owned.length > 0 ? (
        <View style={{ marginTop: space.lg }}>
          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginBottom: 10 }}>
            Owned vehicles
          </Text>
          <View style={styles.grid}>
            {owned.map((v) => (
              <View key={v.id} style={[styles.vehCard, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
                <View style={[styles.vehImg, { backgroundColor: colors.surfaceTertiary }]}>
                  <Image source={{ uri: mediaUrl(v.sprite_image || v.original_image) }} style={{ width: "100%", height: "100%" }} resizeMode="cover" />
                </View>
                <Text variant="caption" numberOfLines={1} style={{ padding: 8 }}>
                  {v.make} {v.model}
                </Text>
              </View>
            ))}
          </View>
        </View>
      ) : null}

      {(p.badges || []).length > 0 ? (
        <View style={{ marginTop: space.lg }}>
          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginBottom: 10 }}>
            Badges ({p.badges.length})
          </Text>
          <View style={styles.badgeRow}>
            {p.badges.slice(0, 8).map((b: any) => (
              <View key={b.id} style={[styles.badge, { backgroundColor: colors.brandTertiary }]}>
                <Award size={18} color={colors.onBrandTertiary} />
              </View>
            ))}
          </View>
        </View>
      ) : null}
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function MiniStat({ value, label, onPress }: { value: any; label: string; onPress?: () => void }) {
  const { colors } = useTheme();
  return (
    <Pressable style={{ alignItems: "center", flex: 1 }} onPress={onPress} disabled={!onPress}>
      <Text variant="h3">{value ?? 0}</Text>
      <Text variant="caption" color={colors.muted}>
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  avatar: { width: 80, height: 80, borderRadius: 40, alignItems: "center", justifyContent: "center" },
  avatarImg: { width: 80, height: 80, borderRadius: 40 },
  tag: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 10, paddingVertical: 4, borderRadius: radius.pill, marginTop: 10 },
  statRow: { flexDirection: "row", marginTop: 18, alignSelf: "stretch" },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  vehCard: { width: "31.5%", borderWidth: 1, borderRadius: radius.md, overflow: "hidden" },
  vehImg: { aspectRatio: 1 },
  badgeRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  badge: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
});
