import React from "react";
import { View, StyleSheet, ScrollView, RefreshControl, ActivityIndicator, ViewStyle } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { AlertTriangle, Inbox } from "lucide-react-native";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { useTheme, space } from "@/src/theme";

export function Screen({
  children,
  scroll = false,
  refreshing,
  onRefresh,
  style,
  padded = true,
  edges = ["top"],
}: {
  children: React.ReactNode;
  scroll?: boolean;
  refreshing?: boolean;
  onRefresh?: () => void;
  style?: ViewStyle;
  padded?: boolean;
  edges?: ("top" | "bottom" | "left" | "right")[];
}) {
  const { colors } = useTheme();
  const pad = padded ? { paddingHorizontal: space.lg } : null;
  return (
    <SafeAreaView edges={edges} style={[styles.safe, { backgroundColor: colors.surface }]}>
      {scroll ? (
        <ScrollView
          contentContainerStyle={[pad, { paddingBottom: 40 }, style]}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
          refreshControl={
            onRefresh ? <RefreshControl refreshing={!!refreshing} onRefresh={onRefresh} tintColor={colors.brandPrimary} /> : undefined
          }
        >
          {children}
        </ScrollView>
      ) : (
        <View style={[styles.flex, pad, style]}>{children}</View>
      )}
    </SafeAreaView>
  );
}

export function Loading({ label }: { label?: string }) {
  const { colors } = useTheme();
  return (
    <View style={styles.center} testID="loading-state">
      <ActivityIndicator size="large" color={colors.brandPrimary} />
      {label ? (
        <Text variant="caption" color={colors.muted} style={{ marginTop: 10 }}>
          {label}
        </Text>
      ) : null}
    </View>
  );
}

export function EmptyState({
  title,
  message,
  actionLabel,
  onAction,
  icon,
}: {
  title: string;
  message?: string;
  actionLabel?: string;
  onAction?: () => void;
  icon?: React.ReactNode;
}) {
  const { colors } = useTheme();
  return (
    <View style={styles.center} testID="empty-state">
      {icon || <Inbox size={44} color={colors.muted} />}
      <Text variant="h3" style={{ marginTop: 14, textAlign: "center" }}>
        {title}
      </Text>
      {message ? (
        <Text variant="body" color={colors.muted} style={{ marginTop: 6, textAlign: "center" }}>
          {message}
        </Text>
      ) : null}
      {actionLabel && onAction ? (
        <View style={{ marginTop: 18 }}>
          <Button title={actionLabel} onPress={onAction} fullWidth={false} testID="empty-action" />
        </View>
      ) : null}
    </View>
  );
}

export function ErrorState({ message, onRetry }: { message?: string; onRetry?: () => void }) {
  const { colors } = useTheme();
  return (
    <View style={styles.center} testID="error-state">
      <AlertTriangle size={44} color={colors.error} />
      <Text variant="h3" style={{ marginTop: 14, textAlign: "center" }}>
        Something went wrong
      </Text>
      <Text variant="body" color={colors.muted} style={{ marginTop: 6, textAlign: "center" }}>
        {message || "Please try again in a moment."}
      </Text>
      {onRetry ? (
        <View style={{ marginTop: 18 }}>
          <Button title="Retry" variant="outline" onPress={onRetry} fullWidth={false} testID="retry-btn" />
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  flex: { flex: 1 },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: 32, minHeight: 240 },
});
