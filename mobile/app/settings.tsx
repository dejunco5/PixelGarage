import React, { useState } from "react";
import { View, StyleSheet, Pressable, Linking } from "react-native";
import { useRouter } from "expo-router";
import { Lock, Download, Trash2, Mail, FileText, ChevronRight, Info, Palette } from "lucide-react-native";
import { Screen } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Text } from "@/src/components/Text";
import { api, ApiError } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError, confirmAction } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

const SUPPORT_EMAIL = "info@pixelgarage.net";

export default function Settings() {
  const { colors } = useTheme();
  const router = useRouter();
  const { logout } = useAuth();
  const [exporting, setExporting] = useState(false);

  const exportData = async () => {
    setExporting(true);
    try {
      await api.post("/account/export");
      notify("Export started", "We're preparing your data export and will email you when it's ready.");
    } catch (e) {
      notifyError((e as ApiError).message);
    } finally {
      setExporting(false);
    }
  };

  const deleteAccount = () => {
    confirmAction(
      "Delete account",
      "This permanently deletes your account and all your data. This cannot be undone.",
      async () => {
        try {
          await api.del("/account");
          await logout();
          router.replace("/(tabs)");
        } catch (e) {
          notifyError((e as ApiError).message);
        }
      },
      true,
    );
  };

  return (
    <Screen scroll>
      <AppHeader title="Settings" back />

      <Section title="Appearance">
        <Row icon={<Palette size={20} color={colors.onSurface} />} label="Themes" onPress={() => router.push("/themes")} testID="settings-themes" />
      </Section>

      <Section title="Account">
        <Row icon={<Lock size={20} color={colors.onSurface} />} label="Change password" onPress={() => router.push("/change-password")} testID="settings-password" />
      </Section>

      <Section title="Data & privacy">
        <Row icon={<Download size={20} color={colors.onSurface} />} label="Export my data" value={exporting ? "Starting…" : undefined} onPress={exportData} testID="settings-export" />
      </Section>

      <Section title="About">
        <Row icon={<Mail size={20} color={colors.onSurface} />} label="Contact support" onPress={() => Linking.openURL(`mailto:${SUPPORT_EMAIL}`)} testID="settings-support" />
        <Row icon={<FileText size={20} color={colors.onSurface} />} label="Terms & Privacy" onPress={() => Linking.openURL("https://pixelgarage.net/privacy")} testID="settings-legal" />
        <Row icon={<Info size={20} color={colors.onSurface} />} label="Version" value="1.0.0" testID="settings-version" />
      </Section>

      <Pressable onPress={deleteAccount} style={[styles.danger, { borderColor: colors.error }]} testID="settings-delete">
        <Trash2 size={18} color={colors.error} />
        <Text variant="bodySemi" color={colors.error} style={{ marginLeft: 8 }}>
          Delete account
        </Text>
      </Pressable>
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  const { colors } = useTheme();
  return (
    <View style={{ marginTop: space.lg }}>
      <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginBottom: 10 }}>
        {title}
      </Text>
      {children}
    </View>
  );
}

function Row({ icon, label, value, onPress, testID }: { icon: React.ReactNode; label: string; value?: string; onPress?: () => void; testID?: string }) {
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} onPress={onPress} disabled={!onPress} style={({ pressed }) => [styles.row, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border, opacity: pressed && onPress ? 0.7 : 1 }]}>
      {icon}
      <Text variant="bodySemi" style={{ flex: 1, marginLeft: 12 }}>
        {label}
      </Text>
      {value ? (
        <Text variant="caption" color={colors.muted} style={{ marginRight: onPress ? 6 : 0 }}>
          {value}
        </Text>
      ) : null}
      {onPress ? <ChevronRight size={18} color={colors.muted} /> : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", borderWidth: 1, borderRadius: radius.md, padding: 16, marginBottom: 10 },
  danger: { flexDirection: "row", alignItems: "center", justifyContent: "center", marginTop: space.xl, padding: 14, borderWidth: 1.5, borderRadius: radius.pill },
});
