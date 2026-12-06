import React, { useState } from "react";
import { View, StyleSheet } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { MailCheck } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError } from "@/src/components/notify";
import { useTheme, space } from "@/src/theme";

export default function Verify() {
  const { colors } = useTheme();
  const router = useRouter();
  const { email } = useLocalSearchParams<{ email?: string }>();
  const { resendVerification } = useAuth();
  const [loading, setLoading] = useState(false);

  const onResend = async () => {
    if (!email) return;
    setLoading(true);
    try {
      await resendVerification(email);
      notify("Sent", "We've sent you a fresh verification link. Check your inbox.");
    } catch (e: any) {
      notifyError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={styles.content}>
        <View style={[styles.icon, { backgroundColor: colors.brandTertiary }]}>
          <MailCheck size={44} color={colors.onBrandTertiary} />
        </View>
        <Text variant="h1" style={styles.center}>
          Check your email
        </Text>
        <Text variant="body" color={colors.muted} style={[styles.center, { marginTop: 10 }]}>
          We sent a verification link{email ? ` to ${email}` : ""}. Tap it to activate your account, then come back and sign in.
        </Text>

        <View style={{ height: space.xl }} />
        <Button title="Resend link" variant="outline" onPress={onResend} loading={loading} testID="verify-resend" />
        <View style={{ height: 12 }} />
        <Button title="Back to sign in" onPress={() => router.replace("/(auth)/login")} testID="verify-back" />
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  content: { flex: 1, padding: space.xl, justifyContent: "center" },
  center: { textAlign: "center" },
  icon: { width: 88, height: 88, borderRadius: 28, alignItems: "center", justifyContent: "center", alignSelf: "center", marginBottom: 20 },
});
