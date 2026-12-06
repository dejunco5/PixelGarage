import React, { useEffect, useState, useRef } from "react";
import { View, StyleSheet, Image, ScrollView, Pressable, TextInput } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { Star, Trash2, MapPin, Share2 } from "lucide-react-native";
import { Screen, Loading, ErrorState } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { PolaroidCard, OffscreenCapture } from "@/src/components/ShareCard";
import { shareViewRef } from "@/src/utils/share";
import { useApiQuery } from "@/src/hooks/useApi";
import { api, mediaUrl } from "@/src/api/client";
import { notifyError, confirmAction } from "@/src/components/notify";
import { useTheme, space, radius, fonts } from "@/src/theme";

export default function VehicleDetail() {
  const { colors } = useTheme();
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const qc = useQueryClient();

  const q = useApiQuery<any>(`/garage/${id}`, { key: ["/garage", id] });
  const [notes, setNotes] = useState("");
  const [owned, setOwned] = useState(false);
  const [saving, setSaving] = useState(false);
  const [sharing, setSharing] = useState(false);
  const polaroidRef = useRef<any>(null);

  const onShare = async () => {
    setSharing(true);
    setTimeout(async () => {
      await shareViewRef(polaroidRef, "Check out this car on PixelGarage");
      setSharing(false);
    }, 450);
  };

  useEffect(() => {
    if (q.data) {
      setNotes(q.data.notes || "");
      setOwned(!!q.data.owned);
    }
  }, [q.data]);

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["/garage"] });
  };

  const toggleOwned = async () => {
    const next = !owned;
    setOwned(next);
    try {
      await api.put(`/garage/${id}/owned`, { owned: next });
      refresh();
    } catch (e: any) {
      setOwned(!next);
      notifyError(e.message);
    }
  };

  const saveNotes = async () => {
    setSaving(true);
    try {
      await api.put(`/garage/${id}/notes`, { notes });
      refresh();
    } catch (e: any) {
      notifyError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const onDelete = () => {
    confirmAction("Remove vehicle", "This will remove it from your garage. This can't be undone.", async () => {
      try {
        await api.del(`/garage/${id}`);
        refresh();
        router.back();
      } catch (e: any) {
        notifyError(e.message);
      }
    }, true);
  };

  if (q.isLoading) return <Screen><AppHeader title="Vehicle" back /><Loading /></Screen>;
  if (q.isError || !q.data) return <Screen><AppHeader title="Vehicle" back /><ErrorState message={q.error?.message} onRetry={() => q.refetch()} /></Screen>;

  const v = q.data;

  return (
    <Screen scroll>
      <AppHeader
        title={`${v.make} ${v.model}`}
        subtitle={v.year || v.vehicle_type}
        back
        right={
          <Pressable testID="vehicle-share" onPress={onShare} hitSlop={8} style={[styles.shareBtn, { backgroundColor: colors.surfaceTertiary }]}>
            <Share2 size={20} color={colors.onSurface} />
          </Pressable>
        }
      />

      <View style={[styles.imgWrap, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
        <Image source={{ uri: mediaUrl(v.sprite_image || v.original_image) }} style={styles.img} resizeMode="cover" />
      </View>

      <View style={styles.tagRow}>
        {v.scanned ? <Tag label="AI Scanned" color={colors.brandSecondary} fg={colors.onBrandSecondary} /> : <Tag label="Manual" color={colors.surfaceTertiary} fg={colors.onSurfaceTertiary} />}
        {v.color ? <Tag label={v.color} color={colors.surfaceTertiary} fg={colors.onSurfaceTertiary} /> : null}
        {v.livery ? <Tag label={v.livery} color={colors.surfaceTertiary} fg={colors.onSurfaceTertiary} /> : null}
      </View>

      {v.vehicle_blurb || v.description ? (
        <Card style={{ marginTop: space.md }}>
          <Text variant="body" color={colors.onSurfaceSecondary}>
            {v.vehicle_blurb || v.description}
          </Text>
        </Card>
      ) : null}

      <View style={styles.specRow}>
        <Spec label="Make" value={v.make} />
        <Spec label="Model" value={v.model} />
      </View>
      <View style={styles.specRow}>
        <Spec label="Year" value={v.year || "—"} />
        <Spec label="Type" value={v.vehicle_type || "—"} />
      </View>

      {v.lat && v.lng ? (
        <View style={[styles.locRow, { borderColor: colors.border }]}>
          <MapPin size={16} color={colors.muted} />
          <Text variant="caption" color={colors.muted}>
            Spotted at {v.lat.toFixed(3)}, {v.lng.toFixed(3)}
          </Text>
        </View>
      ) : null}

      {/* Owned toggle */}
      <Pressable testID="vehicle-owned-toggle" onPress={toggleOwned} style={[styles.ownedRow, { backgroundColor: colors.surfaceSecondary, borderColor: owned ? colors.brandTertiary : colors.border }]}>
        <Star size={20} color={colors.brandTertiary} fill={owned ? colors.brandTertiary : "transparent"} />
        <Text variant="bodySemi" style={{ flex: 1, marginLeft: 10 }}>
          I own this vehicle
        </Text>
        <View style={[styles.switch, { backgroundColor: owned ? colors.brandPrimary : colors.surfaceTertiary }]}>
          <View style={[styles.knob, { backgroundColor: colors.surfaceSecondary, alignSelf: owned ? "flex-end" : "flex-start" }]} />
        </View>
      </Pressable>

      {/* Notes */}
      <Text variant="eyebrow" color={colors.onSurfaceTertiary} style={{ marginTop: space.lg, marginBottom: 8 }}>
        My notes
      </Text>
      <TextInput
        testID="vehicle-notes"
        value={notes}
        onChangeText={setNotes}
        placeholder="Add a personal note…"
        placeholderTextColor={colors.muted}
        multiline
        style={[styles.notes, { backgroundColor: colors.surfaceTertiary, color: colors.onSurface, borderColor: colors.border, fontFamily: fonts.body }]}
      />
      <Button title="Save notes" variant="outline" onPress={saveNotes} loading={saving} testID="vehicle-save-notes" />

      <Pressable onPress={onDelete} style={styles.delete} testID="vehicle-delete">
        <Trash2 size={18} color={colors.error} />
        <Text variant="bodySemi" color={colors.error} style={{ marginLeft: 8 }}>
          Remove from garage
        </Text>
      </Pressable>
      <OffscreenCapture>
        <PolaroidCard ref={polaroidRef} vehicle={v} />
      </OffscreenCapture>
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function Tag({ label, color, fg }: { label: string; color: string; fg: string }) {
  return (
    <View style={[styles.tag, { backgroundColor: color }]}>
      <Text variant="caption" color={fg} style={{ fontSize: 12 }}>
        {label}
      </Text>
    </View>
  );
}
function Spec({ label, value }: { label: string; value: string }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.spec, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
      <Text variant="eyebrow" color={colors.muted} style={{ fontSize: 12 }}>
        {label}
      </Text>
      <Text variant="bodySemi" numberOfLines={1} style={{ marginTop: 2 }}>
        {value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  imgWrap: { aspectRatio: 1.4, borderRadius: radius.lg, overflow: "hidden", borderWidth: 1, marginTop: 4 },
  img: { width: "100%", height: "100%" },
  tagRow: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 12 },
  tag: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: radius.pill },
  specRow: { flexDirection: "row", gap: 10, marginTop: 10 },
  spec: { flex: 1, borderWidth: 1, borderRadius: radius.md, padding: 12 },
  locRow: { flexDirection: "row", alignItems: "center", gap: 8, marginTop: 12, borderWidth: 1, borderRadius: radius.md, padding: 12 },
  ownedRow: { flexDirection: "row", alignItems: "center", borderWidth: 1.5, borderRadius: radius.md, padding: 14, marginTop: space.lg },
  switch: { width: 46, height: 28, borderRadius: 14, padding: 3, justifyContent: "center" },
  knob: { width: 22, height: 22, borderRadius: 11 },
  notes: { borderWidth: 1, borderRadius: radius.md, padding: 14, minHeight: 90, textAlignVertical: "top", fontSize: 15, marginBottom: 12 },
  delete: { flexDirection: "row", alignItems: "center", justifyContent: "center", marginTop: space.lg, padding: 12 },
  shareBtn: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
});
