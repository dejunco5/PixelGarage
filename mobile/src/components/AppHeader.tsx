import React from "react";
import { View, Pressable, StyleSheet, Image } from "react-native";
import { useRouter } from "expo-router";
import { ChevronLeft } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { useTheme } from "@/src/theme";
import { useAuth } from "@/src/auth/AuthContext";
import { mediaUrl } from "@/src/api/client";

export function AppHeader({
  title,
  subtitle,
  back = false,
  right,
  showAvatar = false,
}: {
  title: string;
  subtitle?: string;
  back?: boolean;
  right?: React.ReactNode;
  showAvatar?: boolean;
}) {
  const { colors } = useTheme();
  const router = useRouter();
  const { user } = useAuth();
  const initial = (user?.name || "G").slice(0, 1).toUpperCase();

  return (
    <View style={styles.row}>
      <View style={styles.left}>
        {back ? (
          <Pressable
            testID="header-back"
            onPress={() => router.back()}
            hitSlop={10}
            style={[styles.iconBtn, { backgroundColor: colors.surfaceTertiary }]}
          >
            <ChevronLeft size={24} color={colors.onSurface} />
          </Pressable>
        ) : null}
        <View style={{ flexShrink: 1 }}>
          {subtitle ? (
            <Text variant="eyebrow" color={colors.brandPrimary}>
              {subtitle}
            </Text>
          ) : null}
          <Text variant="h2" numberOfLines={1}>
            {title}
          </Text>
        </View>
      </View>
      <View style={styles.right}>
        {right}
        {showAvatar ? (
          <Pressable testID="header-avatar" onPress={() => router.push("/profile")} hitSlop={8}>
            {user?.picture ? (
              <Image source={{ uri: mediaUrl(user.picture) }} style={styles.avatarImg} />
            ) : (
              <View style={[styles.avatar, { backgroundColor: colors.brandSecondary }]}>
                <Text variant="bodyBold" color={colors.onBrandSecondary}>
                  {initial}
                </Text>
              </View>
            )}
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingVertical: 12, gap: 10 },
  left: { flexDirection: "row", alignItems: "center", gap: 10, flexShrink: 1 },
  right: { flexDirection: "row", alignItems: "center", gap: 12 },
  iconBtn: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
  avatar: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
  avatarImg: { width: 40, height: 40, borderRadius: 20 },
});
