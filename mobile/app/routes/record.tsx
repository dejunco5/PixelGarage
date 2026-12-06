import React, { useEffect, useRef, useState } from "react";
import { View, StyleSheet, Pressable } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { useQueryClient } from "@tanstack/react-query";
import { Play, Square, Navigation } from "lucide-react-native";
import { AppHeader } from "@/src/components/AppHeader";
import { MapCanvas } from "@/src/components/MapCanvas";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { Input } from "@/src/components/Input";
import { ensureLocation, Location } from "@/src/utils/location";
import { LatLng, pathDistanceKm, formatDistance, formatDuration } from "@/src/utils/geo";
import { api, ApiError } from "@/src/api/client";
import { notify, notifyError } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

type Phase = "idle" | "recording" | "stopped";

export default function RecordDrive() {
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();
  const [phase, setPhase] = useState<Phase>("idle");
  const [points, setPoints] = useState<LatLng[]>([]);
  const [elapsed, setElapsed] = useState(0);
  const [name, setName] = useState("");
  const [isPublic, setIsPublic] = useState(false);
  const [saving, setSaving] = useState(false);
  const sub = useRef<Location.LocationSubscription | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const startedAt = useRef<number>(0);

  useEffect(() => {
    return () => {
      sub.current?.remove();
      if (timer.current) clearInterval(timer.current);
    };
  }, []);

  const start = async () => {
    const ok = await ensureLocation();
    if (!ok) return;
    setPoints([]);
    setElapsed(0);
    startedAt.current = Date.now();
    setPhase("recording");
    timer.current = setInterval(() => setElapsed(Math.floor((Date.now() - startedAt.current) / 1000)), 1000);
    sub.current = await Location.watchPositionAsync(
      { accuracy: Location.Accuracy.High, distanceInterval: 8, timeInterval: 3000 },
      (loc) => {
        setPoints((prev) => [...prev, { lat: loc.coords.latitude, lng: loc.coords.longitude }]);
      },
    );
  };

  const stop = () => {
    sub.current?.remove();
    sub.current = null;
    if (timer.current) clearInterval(timer.current);
    setPhase("stopped");
  };

  const distance = pathDistanceKm(points);

  const save = async () => {
    if (points.length < 2) {
      notify("Not enough movement", "We couldn't record a route — move around a bit and try again.");
      return;
    }
    setSaving(true);
    try {
      const res = await api.post("/routes", {
        name: name.trim() || `Drive on ${new Date().toLocaleDateString()}`,
        points,
        duration_sec: elapsed,
        source: "live",
        visibility: isPublic ? "public" : "private",
        driven_at: new Date().toISOString(),
        driven_local_hour: new Date().getHours(),
      });
      qc.invalidateQueries({ queryKey: ["/routes-list"] });
      qc.invalidateQueries({ queryKey: ["/routes/count"] });
      const id = res.id;
      notify("Drive saved!", "Your route is now in My Drives.");
      router.replace(id ? { pathname: "/route/[id]", params: { id } } : "/routes");
    } catch (e) {
      notifyError((e as ApiError).message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <SafeAreaView edges={["top"]} style={[styles.safe, { backgroundColor: colors.surface }]}>
      <View style={{ paddingHorizontal: space.lg }}>
        <AppHeader title="Record a drive" subtitle={phase === "recording" ? "Recording…" : "Live GPS"} back={phase !== "recording"} />
      </View>

      <View style={styles.mapWrap}>
        <MapCanvas path={points} followLast={phase === "recording"} />
      </View>

      <View style={[styles.statsBar, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
        <Stat label="Distance" value={formatDistance(distance)} />
        <View style={[styles.sep, { backgroundColor: colors.divider }]} />
        <Stat label="Time" value={formatDuration(elapsed)} />
        <View style={[styles.sep, { backgroundColor: colors.divider }]} />
        <Stat label="Points" value={String(points.length)} />
      </View>

      <View style={styles.controls}>
        {phase === "idle" ? (
          <>
            <View style={[styles.hint, { backgroundColor: colors.surfaceTertiary }]}>
              <Navigation size={18} color={colors.brandPrimary} />
              <Text variant="caption" color={colors.onSurfaceTertiary} style={{ flex: 1, marginLeft: 8 }}>
                Keep the app open while you drive. We'll trace your route live.
              </Text>
            </View>
            <Button title="Start recording" icon={<Play size={20} color={colors.onBrandPrimary} />} onPress={start} testID="start-record" />
          </>
        ) : phase === "recording" ? (
          <Button title="Stop" variant="destructive" icon={<Square size={18} color={colors.onError} />} onPress={stop} testID="stop-record" />
        ) : (
          <>
            <Input label="Name this drive" testID="route-name" value={name} onChangeText={setName} placeholder={`Drive on ${new Date().toLocaleDateString()}`} />
            <Pressable testID="route-public" onPress={() => setIsPublic((p) => !p)} style={[styles.toggleRow, { borderColor: isPublic ? colors.brandTertiary : colors.border, backgroundColor: colors.surfaceSecondary }]}>
              <Text variant="bodySemi" style={{ flex: 1 }}>
                Share on the community map
              </Text>
              <View style={[styles.switch, { backgroundColor: isPublic ? colors.brandPrimary : colors.surfaceTertiary }]}>
                <View style={[styles.knob, { backgroundColor: colors.surfaceSecondary, alignSelf: isPublic ? "flex-end" : "flex-start" }]} />
              </View>
            </Pressable>
            <Button title="Save drive" onPress={save} loading={saving} testID="save-route" />
            <View style={{ height: 10 }} />
            <Button title="Discard" variant="ghost" onPress={() => router.back()} testID="discard-route" />
          </>
        )}
      </View>
    </SafeAreaView>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  const { colors } = useTheme();
  return (
    <View style={{ flex: 1, alignItems: "center" }}>
      <Text variant="h3">{value}</Text>
      <Text variant="caption" color={colors.muted}>
        {label}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  mapWrap: { flex: 1, marginHorizontal: space.lg, borderRadius: radius.lg, overflow: "hidden" },
  statsBar: { flexDirection: "row", alignItems: "center", marginHorizontal: space.lg, marginTop: 12, borderWidth: 1, borderRadius: radius.md, paddingVertical: 14 },
  sep: { width: 1, height: 32 },
  controls: { padding: space.lg },
  hint: { flexDirection: "row", alignItems: "center", borderRadius: radius.md, padding: 12, marginBottom: 12 },
  toggleRow: { flexDirection: "row", alignItems: "center", borderWidth: 1.5, borderRadius: radius.md, padding: 14, marginBottom: 14 },
  switch: { width: 46, height: 28, borderRadius: 14, padding: 3, justifyContent: "center" },
  knob: { width: 22, height: 22, borderRadius: 11 },
});
