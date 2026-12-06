import React, { useState } from "react";
import { View, StyleSheet, KeyboardAvoidingView, Platform, ScrollView, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { Car } from "lucide-react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Text } from "@/src/components/Text";
import { Input } from "@/src/components/Input";
import { Button } from "@/src/components/Button";
import { useAuth } from "@/src/auth/AuthContext";
import { ApiError } from "@/src/api/client";
import { notifyError } from "@/src/components/notify";
import { useTheme, space } from "@/src/theme";

export default function Login() {
  const { colors } = useTheme();
  const router = useRouter();
  const { login, demoLogin } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const onLogin = async () => {
    if (!email.trim() || !password) return notifyError("Enter your email and password.");
    setLoading(true);
    try {
      const data = await login(email.trim(), password);
      if (data?.mfa_required) {
        router.push("/(auth)/mfa");
        return;
      }
      router.replace("/(tabs)");
    } catch (e) {
      const err = e as ApiError;
      if (err.code === "email_unverified") {
        router.push({ pathname: "/(auth)/verify", params: { email: email.trim() } });
        return;
      }
      notifyError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const onDemo = async () => {
    setDemoLoading(true);
    try {
      await demoLogin();
      router.replace("/(tabs)");
    } catch (e) {
      notifyError((e as ApiError).message);
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.surface }]}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={styles.flex}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <View style={[styles.logo, { backgroundColor: colors.brandPrimary }]}>
            <Car size={40} color={colors.onBrandPrimary} strokeWidth={2.4} />
          </View>
          <Text variant="eyebrow" color={colors.brandPrimary} style={styles.center}>
            Welcome back
          </Text>
          <Text variant="h1" style={styles.center}>
            PixelGarage
          </Text>
          <Text variant="body" color={colors.muted} style={[styles.center, { marginBottom: space.xl }]}>
            Sign in to grow your collection
          </Text>

          <Input
            label="Email"
            testID="login-email"
            value={email}
            onChangeText={setEmail}
            placeholder="you@example.com"
            autoCapitalize="none"
            keyboardType="email-address"
            autoComplete="email"
          />
          <Input
            label="Password"
            testID="login-password"
            value={password}
            onChangeText={setPassword}
            placeholder="Your password"
            secure
            autoCapitalize="none"
          />

          <Pressable onPress={() => router.push("/(auth)/forgot")} hitSlop={8} style={styles.forgot}>
            <Text variant="caption" color={colors.brandPrimary}>
              Forgot password?
            </Text>
          </Pressable>

          <Button title="Sign in" onPress={onLogin} loading={loading} testID="login-submit" />
          <View style={{ height: 12 }} />
          <Button title="Explore as guest" variant="outline" onPress={onDemo} loading={demoLoading} testID="login-demo" />

          <View style={styles.footer}>
            <Text variant="body" color={colors.muted}>
              New here?{" "}
            </Text>
            <Pressable onPress={() => router.push("/(auth)/register")} hitSlop={8} testID="go-register">
              <Text variant="bodyBold" color={colors.brandPrimary}>
                Create an account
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
  content: { padding: space.xl, paddingTop: 40 },
  logo: { width: 76, height: 76, borderRadius: 24, alignItems: "center", justifyContent: "center", alignSelf: "center", marginBottom: 18 },
  center: { textAlign: "center" },
  forgot: { alignSelf: "flex-end", marginBottom: 18, marginTop: -4 },
  footer: { flexDirection: "row", justifyContent: "center", marginTop: 24, alignItems: "center" },
});
