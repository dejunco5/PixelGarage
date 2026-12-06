import React, { useState } from "react";
import { View, StyleSheet, KeyboardAvoidingView, Platform, ScrollView, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Check } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { Input } from "@/src/components/Input";
import { Button } from "@/src/components/Button";
import { AppHeader } from "@/src/components/AppHeader";
import { useAuth } from "@/src/auth/AuthContext";
import { ApiError } from "@/src/api/client";
import { notifyError } from "@/src/components/notify";
import { useTheme, space } from "@/src/theme";

export default function Register() {
  const { colors } = useTheme();
  const router = useRouter();
  const { register } = useAuth();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [accepted, setAccepted] = useState(false);
  const [loading, setLoading] = useState(false);

  const onRegister = async () => {
    if (!name.trim() || !email.trim() || !password) return notifyError("Please fill in all fields.");
    if (!accepted) return notifyError("Please accept the Terms and Privacy Policy to continue.");
    setLoading(true);
    try {
      await register(name.trim(), email.trim(), password, accepted);
      router.replace({ pathname: "/(auth)/verify", params: { email: email.trim() } });
    } catch (e) {
      notifyError((e as ApiError).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Create account" subtitle="Join the garage" back />
      </View>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={styles.flex}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <Input label="Name" testID="register-name" value={name} onChangeText={setName} placeholder="Your name" />
          <Input
            label="Email"
            testID="register-email"
            value={email}
            onChangeText={setEmail}
            placeholder="you@example.com"
            autoCapitalize="none"
            keyboardType="email-address"
          />
          <Input
            label="Password"
            testID="register-password"
            value={password}
            onChangeText={setPassword}
            placeholder="Create a password"
            secure
            autoCapitalize="none"
          />

          <Pressable style={styles.terms} onPress={() => setAccepted((a) => !a)} testID="register-terms">
            <View style={[styles.checkbox, { borderColor: accepted ? colors.brandPrimary : colors.borderStrong, backgroundColor: accepted ? colors.brandPrimary : "transparent" }]}>
              {accepted ? <Check size={15} color={colors.onBrandPrimary} strokeWidth={3} /> : null}
            </View>
            <Text variant="caption" color={colors.muted} style={{ flex: 1 }}>
              I agree to the Terms of Service and Privacy Policy.
            </Text>
          </Pressable>

          <Button title="Create account" onPress={onRegister} loading={loading} testID="register-submit" />

          <View style={styles.footer}>
            <Text variant="body" color={colors.muted}>
              Already have an account?{" "}
            </Text>
            <Pressable onPress={() => router.replace("/(auth)/login")} hitSlop={8} testID="go-login">
              <Text variant="bodyBold" color={colors.brandPrimary}>
                Sign in
              </Text>
            </Pressable>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  flex: { flex: 1 },
  content: { padding: space.xl, paddingTop: 8 },
  terms: { flexDirection: "row", alignItems: "center", gap: 10, marginBottom: 20, marginTop: 4 },
  checkbox: { width: 24, height: 24, borderRadius: 7, borderWidth: 1.5, alignItems: "center", justifyContent: "center" },
  footer: { flexDirection: "row", justifyContent: "center", marginTop: 24, alignItems: "center" },
});
