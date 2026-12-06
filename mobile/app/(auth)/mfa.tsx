import React, { useState } from "react";
import { View, StyleSheet, KeyboardAvoidingView, Platform } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { ShieldCheck } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { Input } from "@/src/components/Input";
import { Button } from "@/src/components/Button";
import { useAuth } from "@/src/auth/AuthContext";
import { notifyError } from "@/src/components/notify";
import { useTheme, space } from "@/src/theme";

export default function Mfa() {
  const { colors } = useTheme();
  const router = useRouter();
  const { mfaVerify } = useAuth();
  const [code, setCode] = useState("");
  const [loading, setLoading] = useState(false);

  const onVerify = async () => {
    if (!code.trim()) return notifyError("Enter the code from your authenticator app.");
    setLoading(true);
    try {
      await mfaVerify(code.trim());
      router.replace("/(tabs)");
    } catch (e: any) {
      notifyError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.surface }]}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={styles.flex}>
        <View style={styles.content}>
          <View style={[styles.icon, { backgroundColor: colors.brandSecondary }]}>
            <ShieldCheck size={40} color={colors.onBrandSecondary} />
          </View>
          <Text variant="h1" style={styles.center}>
            Two-factor
          </Text>
          <Text variant="body" color={colors.muted} style={[styles.center, { marginTop: 8, marginBottom: space.xl }]}>
            Enter the 6-digit code from your authenticator app, or a recovery code.
          </Text>
          <Input
            label="Authentication code"
            testID="mfa-code"
            value={code}
            onChangeText={setCode}
            placeholder="123456"
            keyboardType="number-pad"
            autoFocus
          />
          <Button title="Verify" onPress={onVerify} loading={loading} testID="mfa-submit" />
          <View style={{ height: 12 }} />
          <Button title="Back to sign in" variant="ghost" onPress={() => router.replace("/(auth)/login")} testID="mfa-back" />
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  flex: { flex: 1 },
  content: { flex: 1, padding: space.xl, justifyContent: "center" },
  center: { textAlign: "center" },
  icon: { width: 80, height: 80, borderRadius: 26, alignItems: "center", justifyContent: "center", alignSelf: "center", marginBottom: 18 },
});
