import React, { useState } from "react";
import { View, StyleSheet, Pressable, FlatList, TextInput, ScrollView } from "react-native";
import { useQueryClient } from "@tanstack/react-query";
import { SafeAreaView } from "react-native-safe-area-context";
import { ShieldAlert, Users as UsersIcon, Activity, Lock, Unlock, ShieldCheck, Search } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, ApiError } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError, confirmAction } from "@/src/components/notify";
import { useTheme, space, radius, fonts } from "@/src/theme";

type Tab = "overview" | "users";

export default function Admin() {
  const { colors } = useTheme();
  const { user } = useAuth();
  const [tab, setTab] = useState<Tab>("overview");

  if (!user?.is_admin) {
    return (
      <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
        <View style={{ paddingHorizontal: space.lg }}>
          <AppHeader title="Admin" back />
        </View>
        <EmptyState icon={<ShieldAlert size={44} color={colors.error} />} title="Admins only" message="You don't have access to this area." />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Admin" subtitle="Dashboard" back />
        <View style={[styles.tabs, { backgroundColor: colors.surfaceTertiary }]}>
          <TabBtn active={tab === "overview"} label="Overview" onPress={() => setTab("overview")} testID="admin-tab-overview" />
          <TabBtn active={tab === "users"} label="Users" onPress={() => setTab("users")} testID="admin-tab-users" />
        </View>
      </View>
      {tab === "overview" ? <Overview /> : <UsersTab />}
    </SafeAreaView>
  );
}

function Overview() {
  const { colors } = useTheme();
  const stats = useApiQuery<any>("/admin/user-stats");
  const counts = useApiQuery<any>("/admin/counts");
  const health = useApiQuery<any>("/admin/system-health");

  if (stats.isLoading) return <Loading />;

  return (
    <ScrollView contentContainerStyle={{ padding: space.lg }} showsVerticalScrollIndicator={false}>
      <View>
          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginBottom: 10 }}>
            Members
          </Text>
          <View style={styles.grid}>
            <MiniStat label="Total users" value={stats.data?.total_users} />
            <MiniStat label="Active 7d" value={stats.data?.active_7d} />
            <MiniStat label="New 7d" value={stats.data?.new_7d} />
            <MiniStat label="Admins" value={stats.data?.admins} />
            <MiniStat label="Own key" value={stats.data?.own_key} />
            <MiniStat label="Guests online" value={stats.data?.guests_online} />
          </View>

          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginTop: space.xl, marginBottom: 10 }}>
            Inbox
          </Text>
          <Card>
            <InboxRow label="Open reports" value={counts.data?.reports} />
            <InboxRow label="Contact messages" value={counts.data?.contact} />
            <InboxRow label="Bug reports" value={counts.data?.bug} />
            <InboxRow label="DMCA" value={counts.data?.dmca} />
          </Card>

          <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginTop: space.xl, marginBottom: 10 }}>
            System health
          </Text>
          <Card>
            <HealthRow label="Database" ok={!!health.data?.db?.ok ?? true} detail={health.data?.db?.ok === false ? "Down" : "Connected"} />
            <HealthRow label="Redis" ok={health.data?.redis?.ok !== false} detail={health.data?.redis?.ok === false ? "Down" : "Connected"} />
            <HealthRow label="Email queued" ok={(health.data?.email_outbox?.queued ?? 0) < 50} detail={`${health.data?.email_outbox?.queued ?? 0} queued`} />
            <HealthRow label="Email failed" ok={(health.data?.email_outbox?.failed ?? 0) === 0} detail={`${health.data?.email_outbox?.failed ?? 0} failed`} />
          </Card>
          <View style={{ height: 20 }} />
        </View>
    </ScrollView>
  );
}

function UsersTab() {
  const { colors } = useTheme();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const q = useApiQuery<any>(`/admin/users?q=${encodeURIComponent(search)}`, { key: ["/admin/users", search] });

  const act = (path: string, email: string, label: string, destructive = false) => {
    confirmAction(label, `${label} for ${email}?`, async () => {
      try {
        await api.post(path, { email });
        notify("Done", `${label} applied.`);
        qc.invalidateQueries({ queryKey: ["/admin/users"] });
      } catch (e) {
        notifyError((e as ApiError).message);
      }
    }, destructive);
  };

  const users = q.data?.users || [];

  return (
    <View style={{ flex: 1, paddingHorizontal: space.lg }}>
      <View style={[styles.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
        <Search size={18} color={colors.muted} />
        <TextInput
          testID="admin-user-search"
          value={search}
          onChangeText={setSearch}
          placeholder="Search by name or email"
          placeholderTextColor={colors.muted}
          autoCapitalize="none"
          style={{ flex: 1, color: colors.onSurface, fontFamily: fonts.body, fontSize: 15, paddingVertical: 10 }}
        />
      </View>
      {q.isLoading ? (
        <Loading />
      ) : users.length === 0 ? (
        <EmptyState icon={<UsersIcon size={40} color={colors.muted} />} title="No users found" />
      ) : (
        <FlatList
          data={users}
          keyExtractor={(u) => u.user_id}
          contentContainerStyle={{ paddingBottom: 30, paddingTop: 4 }}
          showsVerticalScrollIndicator={false}
          renderItem={({ item }) => (
            <Card style={{ marginBottom: 10 }} testID={`admin-user-${item.user_id}`}>
              <View style={styles.userHead}>
                <View style={{ flex: 1 }}>
                  <Text variant="bodySemi" numberOfLines={1}>
                    {item.name || "—"}
                  </Text>
                  <Text variant="caption" color={colors.muted} numberOfLines={1}>
                    {item.email}
                  </Text>
                </View>
                {item.is_admin ? <Pill label="Admin" color={colors.brandTertiary} fg={colors.onBrandTertiary} /> : null}
                {item.is_locked ? <Pill label="Locked" color={colors.error} fg={colors.onError} /> : null}
              </View>
              <View style={styles.actions}>
                {item.is_locked ? (
                  <ActionBtn icon={<Unlock size={15} color={colors.success} />} label="Unlock" onPress={() => act("/admin/users/unlock", item.email, "Unlock user")} />
                ) : (
                  <ActionBtn icon={<Lock size={15} color={colors.error} />} label="Lock" onPress={() => act("/admin/users/lock", item.email, "Lock user", true)} />
                )}
                {item.is_admin ? (
                  <ActionBtn icon={<ShieldCheck size={15} color={colors.muted} />} label="Revoke admin" onPress={() => act("/admin/users/revoke", item.email, "Revoke admin", true)} />
                ) : (
                  <ActionBtn icon={<ShieldCheck size={15} color={colors.brandPrimary} />} label="Make admin" onPress={() => act("/admin/users/grant", item.email, "Grant admin")} />
                )}
              </View>
            </Card>
          )}
        />
      )}
    </View>
  );
}

function TabBtn({ active, label, onPress, testID }: { active: boolean; label: string; onPress: () => void; testID?: string }) {
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} onPress={onPress} style={[styles.tabBtn, active && { backgroundColor: colors.brandPrimary }]}>
      <Text variant="bodySemi" color={active ? colors.onBrandPrimary : colors.muted} style={{ fontSize: 14 }}>
        {label}
      </Text>
    </Pressable>
  );
}
function MiniStat({ label, value }: { label: string; value: any }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.mini, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
      <Text variant="h2">{value ?? "—"}</Text>
      <Text variant="caption" color={colors.muted}>
        {label}
      </Text>
    </View>
  );
}
function InboxRow({ label, value }: { label: string; value: any }) {
  const { colors } = useTheme();
  return (
    <View style={styles.inboxRow}>
      <Text variant="body" style={{ flex: 1 }}>
        {label}
      </Text>
      <View style={[styles.count, { backgroundColor: (value ?? 0) > 0 ? colors.brandPrimary : colors.surfaceTertiary }]}>
        <Text variant="bodySemi" color={(value ?? 0) > 0 ? colors.onBrandPrimary : colors.muted}>
          {value ?? 0}
        </Text>
      </View>
    </View>
  );
}
function HealthRow({ label, ok, detail }: { label: string; ok: boolean; detail: string }) {
  const { colors } = useTheme();
  return (
    <View style={styles.inboxRow}>
      <View style={[styles.dot, { backgroundColor: ok ? colors.success : colors.error }]} />
      <Text variant="body" style={{ flex: 1 }}>
        {label}
      </Text>
      <Text variant="caption" color={colors.muted}>
        {detail}
      </Text>
    </View>
  );
}
function Pill({ label, color, fg }: { label: string; color: string; fg: string }) {
  return (
    <View style={[styles.pill, { backgroundColor: color }]}>
      <Text variant="caption" color={fg} style={{ fontSize: 11 }}>
        {label}
      </Text>
    </View>
  );
}
function ActionBtn({ icon, label, onPress }: { icon: React.ReactNode; label: string; onPress: () => void }) {
  const { colors } = useTheme();
  return (
    <Pressable onPress={onPress} style={[styles.actionBtn, { borderColor: colors.border }]}>
      {icon}
      <Text variant="caption" style={{ fontSize: 12, marginLeft: 5 }}>
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  tabs: { flexDirection: "row", borderRadius: radius.pill, padding: 4, marginBottom: 8 },
  tabBtn: { flex: 1, alignItems: "center", paddingVertical: 10, borderRadius: radius.pill },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  mini: { width: "31.5%", borderWidth: 1, borderRadius: radius.md, padding: 12, alignItems: "center" },
  inboxRow: { flexDirection: "row", alignItems: "center", paddingVertical: 10, gap: 10 },
  count: { minWidth: 32, height: 28, borderRadius: 14, alignItems: "center", justifyContent: "center", paddingHorizontal: 8 },
  dot: { width: 10, height: 10, borderRadius: 5 },
  search: { flexDirection: "row", alignItems: "center", gap: 8, borderWidth: 1, borderRadius: radius.md, paddingHorizontal: 12, marginBottom: 12 },
  userHead: { flexDirection: "row", alignItems: "center", gap: 8 },
  actions: { flexDirection: "row", gap: 8, marginTop: 12, flexWrap: "wrap" },
  actionBtn: { flexDirection: "row", alignItems: "center", borderWidth: 1, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 8 },
  pill: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: radius.pill },
});
