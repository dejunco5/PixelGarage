import React from "react";
import { View, StyleSheet, Image, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { KeyRound, Settings as SettingsIcon, LogOut, ChevronRight, Warehouse, Route as RouteIcon, ShieldCheck, LogIn, Award, Compass } from "lucide-react-native";
import { Screen } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { useApiQuery } from "@/src/hooks/useApi";
import { useAuth } from "@/src/auth/AuthContext";
import { mediaUrl } from "@/src/api/client";
import { confirmAction } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

export default function Profile() {
  const { colors } = useTheme();
  const router = useRouter();
  const { user, isAuthed, logout } = useAuth();

  const garage = useApiQuery<any[]>("/garage", { enabled: isAuthed });
  const routeCount = useApiQuery<{ count: number }>("/routes/count", { enabled: isAuthed });

  const onSignOut = () => {
    confirmAction("Sign out", "Are you sure you want to sign out?", async () => {
      await logout();
      router.replace("/(tabs)");
    });
  };

  if (!isAuthed) {
    return (
      <Screen scroll>
        <AppHeader title="Profile" back />
        <Card style={{ marginTop: space.lg, alignItems: "center", paddingVertical: 30 }}>
          <View style={[styles.avatar, { backgroundColor: colors.brandSecondary }]}>
            <LogIn size={32} color={colors.onBrandSecondary} />
          </View>
          <Text variant="h3" style={{ marginTop: 14 }}>
            You're browsing as a guest
          </Text>
          <Text variant="body" color={colors.muted} style={{ marginTop: 6, textAlign: "center" }}>
            Sign in to save cars, track drives and earn badges.
          </Text>
          <View style={{ height: 18, alignSelf: "stretch" }} />
          <Button title="Sign in" onPress={() => router.push("/(auth)/login")} testID="profile-login" />
          <View style={{ height: 10 }} />
          <Button title="Create account" variant="outline" onPress={() => router.push("/(auth)/register")} testID="profile-register" />
        </Card>
      </Screen>
    );
  }

  const memberSince = user?.created_at ? new Date(user.created_at).toLocaleDateString(undefined, { month: "short", year: "numeric" }) : null;

  return (
    <Screen scroll>
      <AppHeader title="Profile" back />

      <Card style={{ marginTop: space.md, alignItems: "center" }}>
        {user?.picture ? (
          <Image source={{ uri: mediaUrl(user.picture) }} style={styles.avatarImg} />
        ) : (
          <View style={[styles.avatar, { backgroundColor: colors.brandPrimary }]}>
            <Text variant="h2" color={colors.onBrandPrimary}>
              {(user?.name || "?").slice(0, 1).toUpperCase()}
            </Text>
          </View>
        )}
        <Text variant="h2" style={{ marginTop: 12 }}>
          {user?.name}
        </Text>
        <Text variant="caption" color={colors.muted}>
          {user?.email}
        </Text>
        {user?.is_admin ? (
          <View style={[styles.adminTag, { backgroundColor: colors.brandTertiary }]}>
            <ShieldCheck size={13} color={colors.onBrandTertiary} />
            <Text variant="caption" color={colors.onBrandTertiary} style={{ fontSize: 12 }}>
              Admin
            </Text>
          </View>
        ) : null}
        {memberSince ? (
          <Text variant="caption" color={colors.muted} style={{ marginTop: 6 }}>
            Member since {memberSince}
          </Text>
        ) : null}
      </Card>

      <View style={styles.stats}>
        <Stat icon={<Warehouse size={18} color={colors.brandPrimary} />} value={String(garage.data?.length ?? "—")} label="Vehicles" />
        <Stat icon={<RouteIcon size={18} color={colors.brandSecondary} />} value={String(routeCount.data?.count ?? "—")} label="Drives" />
      </View>

      <View style={{ marginTop: space.xl }}>
        <MenuItem icon={<Compass size={20} color={colors.onSurface} />} label="Discover" onPress={() => router.push("/discover")} testID="profile-discover" />
        <MenuItem icon={<RouteIcon size={20} color={colors.onSurface} />} label="My Drives" onPress={() => router.push("/routes")} testID="profile-drives" />
        <MenuItem icon={<KeyRound size={20} color={colors.onSurface} />} label="Gemini AI key" value={user?.has_gemini_key ? "Connected" : "Not set"} onPress={() => router.push("/gemini-key")} testID="profile-gemini" />
        {user?.is_admin ? (
          <MenuItem icon={<ShieldCheck size={20} color={colors.onSurface} />} label="Admin dashboard" onPress={() => router.push("/admin")} testID="profile-admin" />
        ) : null}
        <MenuItem icon={<Award size={20} color={colors.onSurface} />} label="Badges & achievements" onPress={() => router.push("/badges")} testID="profile-badges" />
        <MenuItem icon={<SettingsIcon size={20} color={colors.onSurface} />} label="Settings" onPress={() => router.push("/settings")} testID="profile-settings" />
      </View>

      <Pressable onPress={onSignOut} style={styles.signout} testID="profile-signout">
        <LogOut size={18} color={colors.error} />
        <Text variant="bodySemi" color={colors.error} style={{ marginLeft: 8 }}>
          Sign out
        </Text>
      </Pressable>
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function Stat({ icon, value, label }: { icon: React.ReactNode; value: string; label: string }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.stat, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
      {icon}
      <Text variant="h3" style={{ marginTop: 4 }}>
        {value}
      </Text>
      <Text variant="caption" color={colors.muted}>
        {label}
      </Text>
    </View>
  );
}

function MenuItem({ icon, label, value, onPress, testID }: { icon: React.ReactNode; label: string; value?: string; onPress: () => void; testID?: string }) {
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} onPress={onPress} style={({ pressed }) => [styles.menuItem, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border, opacity: pressed ? 0.7 : 1 }]}>
      {icon}
      <Text variant="bodySemi" style={{ flex: 1, marginLeft: 12 }}>
        {label}
      </Text>
      {value ? (
        <Text variant="caption" color={colors.muted} style={{ marginRight: 6 }}>
          {value}
        </Text>
      ) : null}
      <ChevronRight size={18} color={colors.muted} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  avatar: { width: 76, height: 76, borderRadius: 38, alignItems: "center", justifyContent: "center" },
  avatarImg: { width: 76, height: 76, borderRadius: 38 },
  adminTag: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 10, paddingVertical: 4, borderRadius: radius.pill, marginTop: 10 },
  stats: { flexDirection: "row", gap: 10, marginTop: space.lg },
  stat: { flex: 1, borderWidth: 1, borderRadius: radius.lg, padding: 14, alignItems: "center" },
  menuItem: { flexDirection: "row", alignItems: "center", borderWidth: 1, borderRadius: radius.md, padding: 16, marginBottom: 10 },
  signout: { flexDirection: "row", alignItems: "center", justifyContent: "center", marginTop: space.lg, padding: 14 },
});
