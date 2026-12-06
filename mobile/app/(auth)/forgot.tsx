import React, { useState } from "react";
import { View, StyleSheet, KeyboardAvoidingView, Platform } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Text } from "@/src/components/Text";
import { Input } from "@/src/components/Input";
import { Button } from "@/src/components/Button";
import { AppHeader } from "@/src/components/AppHeader";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError } from "@/src/components/notify";
import { useTheme, space } from "@/src/theme";

export default function Forgot() {
  const { colors } = useTheme();
  const router = useRouter();
  const { forgotPassword } = useAuth();
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async () => {
    if (!email.trim()) return notifyError("Enter your email.");
    setLoading(true);
    try {
      await forgotPassword(email.trim());
      notify("Check your inbox", "If an account exists for that email, we've sent a reset link.");
      router.back();
    } catch (e: any) {
      notifyError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Reset password" subtitle="No worries" back />
      </View>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={styles.flex}>
        <View style={styles.content}>
          <Text variant="body" color={colors.muted} style={{ marginBottom: space.lg }}>
            Enter your email and we'll send you a link to reset your password.
          </Text>
          <Input
            label="Email"
            testID="forgot-email"
            value={email}
            onChangeText={setEmail}
            placeholder="you@example.com"
            autoCapitalize="none"
            keyboardType="email-address"
          />
          <Button title="Send reset link" onPress={onSubmit} loading={loading} testID="forgot-submit" />
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  flex: { flex: 1 },
  content: { padding: space.xl },
});
