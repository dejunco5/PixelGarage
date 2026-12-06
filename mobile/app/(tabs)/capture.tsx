import React, { useRef, useState } from "react";
import { View, StyleSheet, Image, Pressable, ScrollView } from "react-native";
import { useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { Camera, ImageIcon, Sparkles, PencilLine, KeyRound, Check } from "lucide-react-native";
import { Screen, Loading } from "@/src/components/Screen";
import { AppHeader } from "@/src/components/AppHeader";
import { Card } from "@/src/components/Card";
import { Text } from "@/src/components/Text";
import { Button } from "@/src/components/Button";
import { Input } from "@/src/components/Input";
import { takePhoto, pickFromLibrary, PickedImage } from "@/src/utils/imagePick";
import { api, ApiError } from "@/src/api/client";
import { useAuth } from "@/src/auth/AuthContext";
import { notify, notifyError, confirmAction } from "@/src/components/notify";
import { useTheme, space, radius } from "@/src/theme";

type Mode = "ai" | "manual";
type Phase = "idle" | "manualForm" | "processing" | "result";

export default function Capture() {
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();
  const { user, isAuthed } = useAuth();

  const [mode, setMode] = useState<Mode>("ai");
  const [phase, setPhase] = useState<Phase>("idle");
  const [image, setImage] = useState<PickedImage | null>(null);
  const [record, setRecord] = useState<any>(null);
  const [owned, setOwned] = useState(false);
  const [collecting, setCollecting] = useState(false);
  const [statusMsg, setStatusMsg] = useState("Identifying your vehicle…");
  const poll = useRef<ReturnType<typeof setTimeout> | null>(null);

  // manual form
  const [form, setForm] = useState({ vehicle_type: "Car", make: "", model: "", year: "", trim: "", color: "" });

  const reset = () => {
    if (poll.current) clearTimeout(poll.current);
    setPhase("idle");
    setImage(null);
    setRecord(null);
    setOwned(false);
    setForm({ vehicle_type: "Car", make: "", model: "", year: "", trim: "", color: "" });
  };

  const canCapture = isAuthed || user?.is_guest;

  const onSource = async (src: "camera" | "library") => {
    if (!canCapture) {
      notify("Sign in", "Create a free account to capture cars.");
      return;
    }
    const img = src === "camera" ? await takePhoto() : await pickFromLibrary();
    if (!img) return;
    setImage(img);
    if (mode === "manual") {
      setPhase("manualForm");
    } else {
      startRecognize(img);
    }
  };

  const startRecognize = async (img: PickedImage) => {
    setPhase("processing");
    setStatusMsg("Identifying your vehicle…");
    try {
      const { job_id } = await api.post("/recognize", { image_base64: img.base64, make_sprite: true });
      pollStatus(job_id);
    } catch (e) {
      const err = e as ApiError;
      if (err.code === "own_key_required") {
        setPhase("idle");
        confirmAction("Gemini key needed", "AI recognition uses your own Google Gemini key. Add it now?", () => router.push("/gemini-key"));
        return;
      }
      setPhase("idle");
      notifyError(err.message);
    }
  };

  const pollStatus = (jobId: string, tries = 0) => {
    poll.current = setTimeout(async () => {
      try {
        const res = await api.get(`/recognize/status/${jobId}`);
        if (res.status === "done") {
          setStatusMsg("Creating your sprite…");
          setRecord(res.record);
          setPhase("result");
          return;
        }
        if (res.status === "error") {
          setPhase("idle");
          notifyError(res.detail || "We couldn't recognize that. Try another photo.");
          return;
        }
        if (tries > 40) {
          setPhase("idle");
          notifyError("This is taking too long. Please try again.");
          return;
        }
        if (tries === 8) setStatusMsg("Creating your sprite…");
        pollStatus(jobId, tries + 1);
      } catch (e) {
        setPhase("idle");
        notifyError((e as ApiError).message);
      }
    }, 1500);
  };

  const submitManual = async () => {
    if (!image) return;
    if (!form.make.trim() || !form.model.trim()) return notifyError("Make and model are required.");
    setPhase("processing");
    setStatusMsg("Saving your vehicle…");
    try {
      const res = await api.post("/capture/manual", {
        image_base64: image.base64,
        vehicle_type: form.vehicle_type || "Car",
        make: form.make.trim(),
        model: form.model.trim(),
        year: form.year.trim() || undefined,
        trim: form.trim.trim() || undefined,
        color: form.color.trim() || undefined,
        blur_boxes: [],
      });
      setRecord(res.record);
      setPhase("result");
    } catch (e) {
      setPhase("manualForm");
      notifyError((e as ApiError).message);
    }
  };

  const collect = async () => {
    if (!record) return;
    setCollecting(true);
    try {
      await api.post(`/garage/${record.id}/collect`, { owned });
      qc.invalidateQueries({ queryKey: ["/garage"] });
      qc.invalidateQueries({ queryKey: ["/feed"] });
      const id = record.id;
      reset();
      notify("Added to garage!", "Your vehicle is now in your collection.");
      router.push({ pathname: "/vehicle/[id]", params: { id } });
    } catch (e) {
      notifyError((e as ApiError).message);
    } finally {
      setCollecting(false);
    }
  };

  // ---- RENDER ----
  if (phase === "processing") {
    return (
      <Screen>
        <AppHeader title="Capture" subtitle="Working…" />
        {image ? <Image source={{ uri: image.uri }} style={styles.processingImg} /> : null}
        <Loading label={statusMsg} />
      </Screen>
    );
  }

  if (phase === "result" && record) {
    return (
      <Screen scroll>
        <AppHeader title="Nice find!" subtitle="Add to garage" />
        <View style={[styles.resultImgWrap, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
          <Image source={{ uri: record.sprite_image?.startsWith("data:") ? record.sprite_image : image?.uri }} style={styles.resultImg} resizeMode="cover" />
        </View>
        <Text variant="h2" style={{ marginTop: 14 }}>
          {record.make} {record.model}
        </Text>
        <Text variant="body" color={colors.muted}>
          {[record.year, record.trim, record.color].filter(Boolean).join(" · ") || record.vehicle_type}
        </Text>
        {record.vehicle_blurb ? (
          <Card style={{ marginTop: 14 }}>
            <Text variant="body" color={colors.onSurfaceSecondary}>
              {record.vehicle_blurb}
            </Text>
          </Card>
        ) : null}

        <Pressable testID="capture-owned" onPress={() => setOwned((o) => !o)} style={[styles.ownedRow, { borderColor: owned ? colors.brandTertiary : colors.border, backgroundColor: colors.surfaceSecondary }]}>
          <View style={[styles.cb, { borderColor: owned ? colors.brandPrimary : colors.borderStrong, backgroundColor: owned ? colors.brandPrimary : "transparent" }]}>
            {owned ? <Check size={14} color={colors.onBrandPrimary} strokeWidth={3} /> : null}
          </View>
          <Text variant="bodySemi">I own this vehicle</Text>
        </Pressable>

        <Button title="Add to garage" onPress={collect} loading={collecting} testID="capture-collect" />
        <View style={{ height: 10 }} />
        <Button title="Discard" variant="ghost" onPress={reset} testID="capture-discard" />
        <View style={{ height: 20 }} />
      </Screen>
    );
  }

  if (phase === "manualForm" && image) {
    return (
      <Screen scroll>
        <AppHeader title="Add details" subtitle="Manual entry" back={false} />
        <View style={[styles.resultImgWrap, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}>
          <Image source={{ uri: image.uri }} style={styles.resultImg} resizeMode="cover" />
        </View>
        <View style={{ height: 16 }} />
        <Input label="Make *" testID="manual-make" value={form.make} onChangeText={(v) => setForm({ ...form, make: v })} placeholder="e.g. Ford" />
        <Input label="Model *" testID="manual-model" value={form.model} onChangeText={(v) => setForm({ ...form, model: v })} placeholder="e.g. Mustang" />
        <View style={styles.formRow}>
          <View style={{ flex: 1 }}>
            <Input label="Year" testID="manual-year" value={form.year} onChangeText={(v) => setForm({ ...form, year: v })} placeholder="2021" keyboardType="number-pad" />
          </View>
          <View style={{ flex: 1 }}>
            <Input label="Color" testID="manual-color" value={form.color} onChangeText={(v) => setForm({ ...form, color: v })} placeholder="Red" />
          </View>
        </View>
        <Input label="Trim" testID="manual-trim" value={form.trim} onChangeText={(v) => setForm({ ...form, trim: v })} placeholder="GT" />
        <Button title="Save vehicle" onPress={submitManual} testID="manual-submit" />
        <View style={{ height: 10 }} />
        <Button title="Cancel" variant="ghost" onPress={reset} testID="manual-cancel" />
        <View style={{ height: 20 }} />
      </Screen>
    );
  }

  // idle
  return (
    <Screen scroll>
      <AppHeader title="Capture" subtitle="Spotted a car?" showAvatar />

      {/* Mode toggle */}
      <View style={[styles.toggle, { backgroundColor: colors.surfaceTertiary }]}>
        <ModeBtn active={mode === "ai"} onPress={() => setMode("ai")} icon={<Sparkles size={16} color={mode === "ai" ? colors.onBrandPrimary : colors.muted} />} label="AI Scan" testID="mode-ai" />
        <ModeBtn active={mode === "manual"} onPress={() => setMode("manual")} icon={<PencilLine size={16} color={mode === "manual" ? colors.onBrandPrimary : colors.muted} />} label="Manual" testID="mode-manual" />
      </View>

      <Card style={{ marginTop: space.lg, alignItems: "center", paddingVertical: 28 }}>
        <View style={[styles.bigIcon, { backgroundColor: colors.brandTertiary }]}>
          {mode === "ai" ? <Sparkles size={34} color={colors.onBrandTertiary} /> : <PencilLine size={34} color={colors.onBrandTertiary} />}
        </View>
        <Text variant="h3" style={{ marginTop: 14, textAlign: "center" }}>
          {mode === "ai" ? "AI-powered recognition" : "Add a car by hand"}
        </Text>
        <Text variant="body" color={colors.muted} style={{ marginTop: 6, textAlign: "center", paddingHorizontal: 10 }}>
          {mode === "ai" ? "Snap a photo and we'll identify the make, model and more." : "Take a photo, then fill in the details yourself — no key needed."}
        </Text>
      </Card>

      <View style={{ marginTop: space.lg, gap: 12 }}>
        <Button title="Take a photo" icon={<Camera size={20} color={colors.onBrandPrimary} />} onPress={() => onSource("camera")} testID="capture-camera" />
        <Button title="Choose from library" variant="outline" icon={<ImageIcon size={20} color={colors.onSurface} />} onPress={() => onSource("library")} testID="capture-library" />
      </View>

      {mode === "ai" && isAuthed && !user?.has_gemini_key ? (
        <Pressable onPress={() => router.push("/gemini-key")} testID="capture-add-key">
          <View style={[styles.keyNote, { backgroundColor: colors.surfaceSecondary, borderColor: colors.warning }]}>
            <KeyRound size={18} color={colors.warning} />
            <Text variant="caption" color={colors.onSurfaceSecondary} style={{ flex: 1, marginLeft: 8 }}>
              AI scan needs your own Gemini key. Tap to add it.
            </Text>
          </View>
        </Pressable>
      ) : null}
      <View style={{ height: 20 }} />
    </Screen>
  );
}

function ModeBtn({ active, onPress, icon, label, testID }: { active: boolean; onPress: () => void; icon: React.ReactNode; label: string; testID?: string }) {
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} onPress={onPress} style={[styles.modeBtn, active && { backgroundColor: colors.brandPrimary }]}>
      {icon}
      <Text variant="bodySemi" color={active ? colors.onBrandPrimary : colors.muted} style={{ fontSize: 14 }}>
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  toggle: { flexDirection: "row", borderRadius: radius.pill, padding: 4, marginTop: 6 },
  modeBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, paddingVertical: 11, borderRadius: radius.pill },
  bigIcon: { width: 72, height: 72, borderRadius: 24, alignItems: "center", justifyContent: "center" },
  keyNote: { flexDirection: "row", alignItems: "center", borderWidth: 1, borderRadius: radius.md, padding: 12, marginTop: 14 },
  processingImg: { width: "100%", height: 200, borderRadius: radius.lg, marginVertical: 12 },
  resultImgWrap: { aspectRatio: 1.3, borderRadius: radius.lg, overflow: "hidden", borderWidth: 1 },
  resultImg: { width: "100%", height: "100%" },
  ownedRow: { flexDirection: "row", alignItems: "center", gap: 10, borderWidth: 1.5, borderRadius: radius.md, padding: 14, marginVertical: space.lg },
  cb: { width: 24, height: 24, borderRadius: 7, borderWidth: 1.5, alignItems: "center", justifyContent: "center" },
  formRow: { flexDirection: "row", gap: 10 },
});
