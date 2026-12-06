import React, { useState } from "react";
import { View, StyleSheet, KeyboardAvoidingView, Platform } from "react-native";
import { useRouter } from "expo-router";
import { Screen } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Input } from "@/src/components/Input";
import { Button } from "@/src/components/Button";
import { api, ApiError } from "@/src/api/client";
import { notify, notifyError } from "@/src/components/notify";

export default function ChangePassword() {
  const router = useRouter();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    if (!current || !next) return notifyError("Fill in both fields.");
    setLoading(true);
    try {
      await api.post("/profile/change-password", { current_password: current, new_password: next });
      notify("Done", "Your password has been updated.");
      router.back();
    } catch (e) {
      notifyError((e as ApiError).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen scroll>
      <AppHeader title="Change password" back />
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <View style={{ height: 8 }} />
        <Input label="Current password" testID="cp-current" value={current} onChangeText={setCurrent} secure autoCapitalize="none" />
        <Input label="New password" testID="cp-new" value={next} onChangeText={setNext} secure autoCapitalize="none" />
        <Button title="Update password" onPress={submit} loading={loading} testID="cp-submit" />
      </KeyboardAvoidingView>
    </Screen>
  );
}

const styles = StyleSheet.create({});
