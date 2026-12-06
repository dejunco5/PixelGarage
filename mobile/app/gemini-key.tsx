import React, { useState } from "react";
import { View, StyleSheet, Pressable, Linking, KeyboardAvoidingView, Platform } from "react-native";
import { useRouter } from "expo-router";
import { KeyRound, Check, ExternalLink, Trash2 } from "lucide-react-native";
import { Screen } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Input } from "@/src/components/Input";
import { Button } from "@/src/components/Button";
import { api, ApiError } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError, confirmAction } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

export default function GeminiKey() {
  const { colors } = useTheme();
  const router = useRouter();
  const { user, checkAuth } = useAuth();
  const [key, setKey] = useState("");
  const [saving, setSaving] = useState(false);
  const hasKey = !!user?.has_gemini_key;

  const save = async () => {
    if (!key.trim()) return notifyError("Paste your Gemini API key.");
    setSaving(true);
    try {
      await api.post("/profile/gemini-key", { api_key: key.trim() });
      await checkAuth();
      setKey("");
      notify("Saved!", "Your Gemini key is ready. You can now scan vehicles with AI.");
      router.back();
    } catch (e) {
      notifyError((e as ApiError).message);
    } finally {
      setSaving(false);
    }
  };

  const remove = () => {
    confirmAction("Remove key", "AI recognition will stop working until you add a key again.", async () => {
      try {
        await api.del("/profile/gemini-key");
        await checkAuth();
        notify("Removed", "Your Gemini key has been deleted.");
      } catch (e) {
        notifyError((e as ApiError).message);
      }
    }, true);
  };

  return (
    <Screen scroll>
      <AppHeader title="Gemini AI key" subtitle="Bring your own key" back />
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <View style={[styles.statusRow, { backgroundColor: hasKey ? colors.surfaceSecondary : colors.surfaceTertiary, borderColor: hasKey ? colors.success : colors.border }]}>
          <View style={[styles.statusIcon, { backgroundColor: hasKey ? colors.success : colors.surfaceTertiary }]}>
            {hasKey ? <Check size={18} color={colors.onSuccess} strokeWidth={3} /> : <KeyRound size={18} color={colors.muted} />}
          </View>
          <Text variant="bodySemi" style={{ flex: 1 }}>
            {hasKey ? "A key is connected" : "No key connected yet"}
          </Text>
        </View>

        <Card style={{ marginTop: space.lg }}>
          <Text variant="body" color={colors.onSurfaceSecondary}>
            PixelGarage uses your own free Google Gemini API key for AI vehicle recognition. Your key is encrypted and never shared.
          </Text>
          <Pressable style={styles.link} onPress={() => Linking.openURL("https://aistudio.google.com/apikey")} testID="gemini-get-key">
            <ExternalLink size={16} color={colors.brandPrimary} />
            <Text variant="bodySemi" color={colors.brandPrimary} style={{ marginLeft: 6 }}>
              Get a free key at Google AI Studio
            </Text>
          </Pressable>
        </Card>

        <View style={{ height: space.lg }} />
        <Input
          label={hasKey ? "Replace key" : "Gemini API key"}
          testID="gemini-key-input"
          value={key}
          onChangeText={setKey}
          placeholder="AIza…"
          autoCapitalize="none"
          secure
        />
        <Button title={hasKey ? "Update key" : "Save key"} onPress={save} loading={saving} testID="gemini-key-save" />

        {hasKey ? (
          <Pressable onPress={remove} style={styles.remove} testID="gemini-key-remove">
            <Trash2 size={18} color={colors.error} />
            <Text variant="bodySemi" color={colors.error} style={{ marginLeft: 8 }}>
              Remove key
            </Text>
          </Pressable>
        ) : null}
        <View style={{ height: 20 }} />
      </KeyboardAvoidingView>
    </Screen>
  );
}

const styles = StyleSheet.create({
  statusRow: { flexDirection: "row", alignItems: "center", gap: 12, borderWidth: 1.5, borderRadius: radius.md, padding: 14, marginTop: 4 },
  statusIcon: { width: 32, height: 32, borderRadius: 16, alignItems: "center", justifyContent: "center" },
  link: { flexDirection: "row", alignItems: "center", marginTop: 12 },
  remove: { flexDirection: "row", alignItems: "center", justifyContent: "center", marginTop: space.lg, padding: 12 },
});
