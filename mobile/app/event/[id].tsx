import React, { useState } from "react";
import { View, StyleSheet, Image, Linking, Pressable } from "react-native";
import { useLocalSearchParams } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { CalendarDays, MapPin, Users, Heart, CheckCircle2, ExternalLink } from "lucide-react-native";
import { Screen, Loading, ErrorState } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { MapCanvas } from "@/src/components/MapCanvas";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, mediaUrl, ApiError } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError } from "@/src/components/notify";
import { getCurrentPosition } from "@/src/utils/location";
import { useTheme, space, radius } from "@/src/theme";

export default function EventDetail() {
  const { colors } = useTheme();
  const { id } = useLocalSearchParams<{ id: string }>();
  const { isAuthed } = useAuth();
  const qc = useQueryClient();
  const q = useApiQuery<any>(`/events/${id}`, { key: ["/event", id] });
  const [busy, setBusy] = useState(false);
  const [local, setLocal] = useState<{ is_interested?: boolean; interested_count?: number; is_checked_in?: boolean; checkin_count?: number } | null>(null);

  const e = q.data;
  const v = { ...e, ...local };

  const requireAuth = () => {
    if (!isAuthed) {
      notify("Sign in", "Create a free account to RSVP and check in.");
      return false;
    }
    return true;
  };

  const toggleInterested = async () => {
    if (!requireAuth()) return;
    setBusy(true);
    try {
      const res = await api.post(`/events/${id}/interested`);
      setLocal((l) => ({ ...l, is_interested: res.is_interested, interested_count: res.interested_count }));
    } catch (err) {
      notifyError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  };

  const checkIn = async () => {
    if (!requireAuth()) return;
    setBusy(true);
    try {
      const pos = await getCurrentPosition();
      const res = await api.post(`/events/${id}/checkin`, { lat: pos?.lat, lng: pos?.lng });
      setLocal((l) => ({ ...l, is_checked_in: res.is_checked_in, checkin_count: res.checkin_count }));
      qc.invalidateQueries({ queryKey: ["/event", id] });
      notify("Checked in!", "Enjoy the event.");
    } catch (err) {
      notifyError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  };

  if (q.isLoading) return <Screen><AppHeader title="Event" back /><Loading /></Screen>;
  if (q.isError || !e) return <Screen><AppHeader title="Event" back /><ErrorState message={q.error?.message} onRetry={() => q.refetch()} /></Screen>;

  const start = v.next_start_at || v.start_at;
  const loc = v.location;

  return (
    <Screen scroll>
      <AppHeader title={v.title} subtitle={v.type} back />
      {v.cover_image ? (
        <Image source={{ uri: mediaUrl(v.cover_image) }} style={styles.cover} resizeMode="cover" />
      ) : (
        <View style={[styles.cover, { backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center" }]}>
          <CalendarDays size={40} color={colors.onBrandSecondary} />
        </View>
      )}

      <View style={styles.metaRow}>
        <CalendarDays size={18} color={colors.brandPrimary} />
        <Text variant="bodySemi" style={{ marginLeft: 8 }}>
          {start ? new Date(start).toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "TBA"}
        </Text>
      </View>
      {loc?.name ? (
        <View style={styles.metaRow}>
          <MapPin size={18} color={colors.brandPrimary} />
          <Text variant="body" style={{ marginLeft: 8, flex: 1 }}>
            {loc.name}
            {loc.address ? `, ${loc.address}` : ""}
          </Text>
        </View>
      ) : null}
      <View style={styles.metaRow}>
        <Users size={18} color={colors.brandPrimary} />
        <Text variant="body" style={{ marginLeft: 8 }}>
          {v.interested_count || 0} interested · {v.checkin_count || 0} checked in
        </Text>
      </View>

      {v.description ? (
        <Card style={{ marginTop: space.md }}>
          <Text variant="body" color={colors.onSurfaceSecondary}>
            {v.description}
          </Text>
        </Card>
      ) : null}

      {loc?.lat && loc?.lng ? (
        <View style={[styles.mapWrap, { borderColor: colors.border }]}>
          <MapCanvas markers={[{ lat: loc.lat, lng: loc.lng, title: v.title }]} />
        </View>
      ) : null}

      {v.url ? (
        <Pressable style={styles.link} onPress={() => Linking.openURL(v.url)} testID="event-link">
          <ExternalLink size={16} color={colors.brandPrimary} />
          <Text variant="bodySemi" color={colors.brandPrimary} style={{ marginLeft: 6 }}>
            Event website
          </Text>
        </Pressable>
      ) : null}

      <View style={{ marginTop: space.lg }}>
        <Button
          title={v.is_interested ? "Interested ✓" : "I'm interested"}
          variant={v.is_interested ? "secondary" : "outline"}
          icon={<Heart size={18} color={v.is_interested ? colors.onBrandSecondary : colors.onSurface} fill={v.is_interested ? colors.onBrandSecondary : "transparent"} />}
          onPress={toggleInterested}
          loading={busy}
          testID="event-interested"
        />
        {v.can_checkin ? (
          <>
            <View style={{ height: 10 }} />
            <Button
              title={v.is_checked_in ? "Checked in ✓" : "Check in"}
              icon={<CheckCircle2 size={18} color={colors.onBrandPrimary} />}
              onPress={checkIn}
              loading={busy}
              disabled={v.is_checked_in}
              testID="event-checkin"
            />
          </>
        ) : null}
      </View>
      <View style={{ height: 20 }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  cover: { width: "100%", height: 180, borderRadius: radius.lg, marginTop: 4 },
  metaRow: { flexDirection: "row", alignItems: "center", marginTop: 12 },
  mapWrap: { height: 180, borderRadius: radius.lg, overflow: "hidden", borderWidth: 1, marginTop: space.md },
  link: { flexDirection: "row", alignItems: "center", marginTop: space.md },
});
