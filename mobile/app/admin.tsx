import React, { useState } from "react";
import { View, StyleSheet, Pressable, FlatList, TextInput, ScrollView } from "react-native";
import { useQueryClient } from "@tanstack/react-query";
import { SafeAreaView } from "react-native-safe-area-context";
import { ShieldAlert, Users as UsersIcon, Activity, Lock, Unlock, ShieldCheck, Search, Inbox, Flag, Rss, Server, Trash2, Plus, RotateCw, Check, X } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Loading, EmptyState } from "@/src/components/Screen";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, ApiError } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError, confirmAction } from "@/src/components/notify";
import { useTheme, space, radius, fonts } from "@/src/theme";

type Tab = "overview" | "users" | "inbox" | "security" | "news" | "system";
const TABS: { id: Tab; label: string }[] = [
  { id: "overview", label: "Overview" },
  { id: "users", label: "Users" },
  { id: "inbox", label: "Inbox" },
  { id: "security", label: "Security" },
  { id: "news", label: "News" },
  { id: "system", label: "System" },
];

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
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.tabScroll}>
          {TABS.map((t) => (
            <TabBtn key={t.id} active={tab === t.id} label={t.label} onPress={() => setTab(t.id)} testID={`admin-tab-${t.id}`} />
          ))}
        </ScrollView>
      </View>
      {tab === "overview" ? <Overview /> : tab === "users" ? <UsersTab /> : tab === "inbox" ? <InboxTab /> : tab === "security" ? <SecurityTab /> : tab === "news" ? <NewsTab /> : <SystemTab />}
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
            <HealthRow label="Database" ok={health.data?.db ? health.data.db.ok !== false : true} detail={health.data?.db ? "Connected" : "—"} />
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
    <Pressable testID={testID} onPress={onPress} style={[styles.tabBtn, { backgroundColor: active ? colors.brandPrimary : colors.surfaceTertiary }]}>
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

function SectionLabel({ children }: { children: React.ReactNode }) {
  const { colors } = useTheme();
  return (
    <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginTop: space.lg, marginBottom: 10 }}>
      {children}
    </Text>
  );
}

function InboxTab() {
  const { colors } = useTheme();
  const qc = useQueryClient();
  const reports = useApiQuery<any>("/admin/reports", { key: ["/admin/reports"] });
  const contact = useApiQuery<any>("/admin/contact", { key: ["/admin/contact"] });
  const bug = useApiQuery<any>("/admin/bug", { key: ["/admin/bug"] });

  const clearReport = (r: any) => {
    confirmAction("Clear report", "Dismiss this report?", async () => {
      try {
        await api.post("/admin/reports/clear", { target_type: r.target_type, target_id: r.target_id });
        qc.invalidateQueries({ queryKey: ["/admin/reports"] });
      } catch (e) { notifyError((e as ApiError).message); }
    });
  };

  if (reports.isLoading) return <Loading />;
  const reps = reports.data?.reports || [];
  const msgs = contact.data?.messages || [];
  const bugs = bug.data?.bugs || bug.data?.items || [];

  return (
    <ScrollView contentContainerStyle={{ padding: space.lg }} showsVerticalScrollIndicator={false}>
      <SectionLabel>Content reports ({reps.length})</SectionLabel>
      {reps.length === 0 ? <Text variant="caption" color={colors.muted}>No open reports.</Text> : reps.map((r: any, i: number) => (
        <Card key={i} style={{ marginBottom: 10 }}>
          <View style={styles.userHead}>
            <View style={{ flex: 1 }}>
              <Text variant="bodySemi">{r.target_type} · {r.count} report(s)</Text>
              <Text variant="caption" color={colors.muted} numberOfLines={2}>{(r.reasons || []).map((x: any) => x.reason).join(", ")}</Text>
            </View>
            <Pressable onPress={() => clearReport(r)} style={[styles.actionBtn, { borderColor: colors.border }]}>
              <Check size={15} color={colors.success} />
              <Text variant="caption" style={{ fontSize: 12, marginLeft: 5 }}>Clear</Text>
            </Pressable>
          </View>
        </Card>
      ))}

      <SectionLabel>Contact messages ({msgs.length})</SectionLabel>
      {msgs.length === 0 ? <Text variant="caption" color={colors.muted}>No messages.</Text> : msgs.slice(0, 20).map((m: any, i: number) => (
        <Card key={i} style={{ marginBottom: 10 }}>
          <Text variant="bodySemi">{m.email || m.name || "Message"}</Text>
          <Text variant="caption" color={colors.muted} numberOfLines={3}>{m.message || m.body}</Text>
        </Card>
      ))}

      <SectionLabel>Bug reports ({bugs.length})</SectionLabel>
      {bugs.length === 0 ? <Text variant="caption" color={colors.muted}>No bug reports.</Text> : bugs.slice(0, 20).map((b: any, i: number) => (
        <Card key={i} style={{ marginBottom: 10 }}>
          <Text variant="bodySemi" numberOfLines={2}>{b.description || b.message || b.title || "Bug"}</Text>
          {b.email ? <Text variant="caption" color={colors.muted}>{b.email}</Text> : null}
        </Card>
      ))}
      <View style={{ height: 20 }} />
    </ScrollView>
  );
}

function SecurityTab() {
  const { colors } = useTheme();
  const qc = useQueryClient();
  const events = useApiQuery<any>("/admin/security-events?limit=50", { key: ["/admin/security-events"] });
  const blocked = useApiQuery<any>("/admin/security/blocked-ips", { key: ["/admin/blocked-ips"] });
  const [ip, setIp] = useState("");

  const blockIp = async () => {
    if (!ip.trim()) return;
    try {
      await api.post("/admin/security/block-ip", { ip: ip.trim(), hours: 24 });
      setIp("");
      qc.invalidateQueries({ queryKey: ["/admin/blocked-ips"] });
    } catch (e) { notifyError((e as ApiError).message); }
  };
  const unblock = async (addr: string) => {
    try {
      await api.post("/admin/security/unblock-ip", { ip: addr });
      qc.invalidateQueries({ queryKey: ["/admin/blocked-ips"] });
    } catch (e) { notifyError((e as ApiError).message); }
  };

  if (events.isLoading) return <Loading />;
  const evs = events.data?.events || [];
  const bl = blocked.data?.blocked || [];

  return (
    <ScrollView contentContainerStyle={{ padding: space.lg }} showsVerticalScrollIndicator={false}>
      <SectionLabel>Block an IP</SectionLabel>
      <View style={[styles.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
        <TextInput testID="admin-ip-input" value={ip} onChangeText={setIp} placeholder="e.g. 203.0.113.5" placeholderTextColor={colors.muted} autoCapitalize="none" style={{ flex: 1, color: colors.onSurface, fontFamily: fonts.body, fontSize: 15, paddingVertical: 10 }} />
        <Pressable onPress={blockIp} testID="admin-block-ip" style={[styles.actionBtn, { borderColor: colors.border }]}>
          <Lock size={15} color={colors.error} />
          <Text variant="caption" style={{ fontSize: 12, marginLeft: 5 }}>Block</Text>
        </Pressable>
      </View>

      <SectionLabel>Blocked IPs ({bl.length})</SectionLabel>
      {bl.length === 0 ? <Text variant="caption" color={colors.muted}>None blocked.</Text> : bl.map((b: any, i: number) => (
        <Card key={i} style={{ marginBottom: 10 }}>
          <View style={styles.userHead}>
            <View style={{ flex: 1 }}>
              <Text variant="bodySemi">{b.ip}</Text>
              {b.reason ? <Text variant="caption" color={colors.muted}>{b.reason}</Text> : null}
            </View>
            <Pressable onPress={() => unblock(b.ip)} style={[styles.actionBtn, { borderColor: colors.border }]}>
              <Unlock size={15} color={colors.success} />
              <Text variant="caption" style={{ fontSize: 12, marginLeft: 5 }}>Unblock</Text>
            </Pressable>
          </View>
        </Card>
      ))}

      <SectionLabel>Recent security events</SectionLabel>
      {evs.slice(0, 40).map((e: any, i: number) => (
        <View key={i} style={[styles.evRow, { borderBottomColor: colors.divider }]}>
          <Text variant="caption" style={{ flex: 1 }}>{e.event}</Text>
          <Text variant="caption" color={colors.muted} numberOfLines={1}>{e.email || e.ip || ""}</Text>
        </View>
      ))}
      <View style={{ height: 20 }} />
    </ScrollView>
  );
}

function NewsTab() {
  const { colors } = useTheme();
  const qc = useQueryClient();
  const q = useApiQuery<any[]>("/admin/news-sources", { key: ["/admin/news-sources"] });
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");

  const refresh = () => qc.invalidateQueries({ queryKey: ["/admin/news-sources"] });
  const add = async () => {
    if (!name.trim() || !url.trim()) return;
    try {
      await api.post("/admin/news-sources", { name: name.trim(), url: url.trim(), vehicle_type: "Car" });
      setName(""); setUrl(""); refresh();
    } catch (e) { notifyError((e as ApiError).message); }
  };
  const toggle = async (s: any) => {
    try { await api.post(`/admin/news-sources/${s.id}`, { enabled: !s.enabled }); refresh(); }
    catch (e) { notifyError((e as ApiError).message); }
  };
  const remove = (s: any) => confirmAction("Delete source", `Remove ${s.name}?`, async () => {
    try { await api.post(`/admin/news-sources/${s.id}/delete`); refresh(); }
    catch (e) { notifyError((e as ApiError).message); }
  }, true);

  if (q.isLoading) return <Loading />;
  const sources = q.data || [];

  return (
    <ScrollView contentContainerStyle={{ padding: space.lg }} showsVerticalScrollIndicator={false}>
      <SectionLabel>Add news source</SectionLabel>
      <View style={[styles.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
        <TextInput testID="news-name" value={name} onChangeText={setName} placeholder="Name" placeholderTextColor={colors.muted} style={{ flex: 1, color: colors.onSurface, fontFamily: fonts.body, fontSize: 14, paddingVertical: 10 }} />
      </View>
      <View style={[styles.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
        <TextInput testID="news-url" value={url} onChangeText={setUrl} placeholder="https://feed-url" placeholderTextColor={colors.muted} autoCapitalize="none" style={{ flex: 1, color: colors.onSurface, fontFamily: fonts.body, fontSize: 14, paddingVertical: 10 }} />
        <Pressable onPress={add} testID="news-add" style={[styles.actionBtn, { borderColor: colors.border }]}>
          <Plus size={15} color={colors.brandPrimary} />
          <Text variant="caption" style={{ fontSize: 12, marginLeft: 5 }}>Add</Text>
        </Pressable>
      </View>

      <SectionLabel>Sources ({sources.length})</SectionLabel>
      {sources.map((s: any) => (
        <Card key={s.id} style={{ marginBottom: 10 }}>
          <View style={styles.userHead}>
            <View style={{ flex: 1 }}>
              <Text variant="bodySemi" numberOfLines={1}>{s.name}</Text>
              <Text variant="caption" color={colors.muted} numberOfLines={1}>{s.url}</Text>
            </View>
            <Pressable onPress={() => toggle(s)} testID={`news-toggle-${s.id}`} style={[styles.pill, { backgroundColor: s.enabled ? colors.success : colors.surfaceTertiary }]}>
              <Text variant="caption" color={s.enabled ? colors.onSuccess : colors.muted} style={{ fontSize: 11 }}>{s.enabled ? "On" : "Off"}</Text>
            </Pressable>
            <Pressable onPress={() => remove(s)} hitSlop={6} style={{ marginLeft: 8 }}>
              <Trash2 size={17} color={colors.error} />
            </Pressable>
          </View>
        </Card>
      ))}
      <View style={{ height: 20 }} />
    </ScrollView>
  );
}

function SystemTab() {
  const { colors } = useTheme();
  const qc = useQueryClient();
  const checklist = useApiQuery<any>("/admin/launch-checklist", { key: ["/admin/launch-checklist"] });
  const outbox = useApiQuery<any>("/admin/email-outbox", { key: ["/admin/email-outbox"] });

  const toggleItem = async (item: any) => {
    try { await api.post("/admin/launch-checklist/toggle", { item_id: item.id, done: !item.done }); qc.invalidateQueries({ queryKey: ["/admin/launch-checklist"] }); }
    catch (e) { notifyError((e as ApiError).message); }
  };
  const retryFailed = async () => {
    try { await api.post("/admin/email-outbox/retry", { all_failed: true }); qc.invalidateQueries({ queryKey: ["/admin/email-outbox"] }); notify("Retrying", "Queued failed emails for another attempt."); }
    catch (e) { notifyError((e as ApiError).message); }
  };

  if (checklist.isLoading) return <Loading />;
  const items = checklist.data?.items || [];
  const counts = outbox.data?.counts || {};

  return (
    <ScrollView contentContainerStyle={{ padding: space.lg }} showsVerticalScrollIndicator={false}>
      <SectionLabel>Launch checklist ({checklist.data?.done}/{checklist.data?.total})</SectionLabel>
      {items.map((it: any) => (
        <Pressable key={it.id} testID={`launch-${it.id}`} onPress={() => toggleItem(it)} style={[styles.checkRow, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
          <View style={[styles.cbox, { backgroundColor: it.done ? colors.success : colors.surfaceTertiary, borderColor: it.done ? colors.success : colors.borderStrong }]}>
            {it.done ? <Check size={13} color={colors.onSuccess} strokeWidth={3} /> : null}
          </View>
          <Text variant="body" style={{ flex: 1 }}>{it.label || it.title || it.id}</Text>
        </Pressable>
      ))}

      <SectionLabel>Email outbox</SectionLabel>
      <Card>
        <View style={styles.inboxRow}><Text variant="body" style={{ flex: 1 }}>Queued</Text><Text variant="bodySemi">{counts.queued ?? 0}</Text></View>
        <View style={styles.inboxRow}><Text variant="body" style={{ flex: 1 }}>Sent</Text><Text variant="bodySemi">{counts.sent ?? 0}</Text></View>
        <View style={styles.inboxRow}><Text variant="body" style={{ flex: 1 }}>Failed</Text><Text variant="bodySemi" color={(counts.failed ?? 0) > 0 ? colors.error : colors.onSurface}>{counts.failed ?? 0}</Text></View>
        {(counts.failed ?? 0) > 0 ? (
          <Pressable onPress={retryFailed} testID="outbox-retry" style={[styles.actionBtn, { borderColor: colors.border, alignSelf: "flex-start", marginTop: 8 }]}>
            <RotateCw size={15} color={colors.brandPrimary} />
            <Text variant="caption" style={{ fontSize: 12, marginLeft: 5 }}>Retry failed</Text>
          </Pressable>
        ) : null}
      </Card>
      <View style={{ height: 20 }} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  tabs: { flexDirection: "row", borderRadius: radius.pill, padding: 4, marginBottom: 8 },
  tabScroll: { gap: 8, paddingBottom: 10, paddingRight: 8 },
  tabBtn: { paddingHorizontal: 16, paddingVertical: 9, borderRadius: radius.pill },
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
  evRow: { flexDirection: "row", alignItems: "center", gap: 10, paddingVertical: 10, borderBottomWidth: 1 },
  checkRow: { flexDirection: "row", alignItems: "center", gap: 12, borderWidth: 1, borderRadius: radius.md, padding: 14, marginBottom: 8 },
  cbox: { width: 24, height: 24, borderRadius: 7, borderWidth: 1.5, alignItems: "center", justifyContent: "center" },
});
