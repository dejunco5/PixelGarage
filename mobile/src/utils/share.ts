import { Platform } from "react-native";
import { captureRef } from "react-native-view-shot";
import * as Sharing from "expo-sharing";
import { notify, notifyError } from "@/src/components/notify";

// Capture a React view (by ref) to an image and open the OS share sheet
// (Instagram, Messages, etc. appear there). Web preview can't share natively.
export async function shareViewRef(ref: any, message?: string) {
  if (Platform.OS === "web") {
    notify("Open on your phone", "Sharing a card to Instagram and Messages works in the mobile app.");
    return;
  }
  try {
    const uri = await captureRef(ref, { format: "png", quality: 1, result: "tmpfile" });
    const can = await Sharing.isAvailableAsync();
    if (!can) {
      notify("Sharing unavailable", "Sharing isn't available on this device.");
      return;
    }
    await Sharing.shareAsync(uri, { mimeType: "image/png", dialogTitle: message || "Share from PixelGarage", UTI: "public.png" });
  } catch (e: any) {
    notifyError(e?.message || "Could not create the share image.");
  }
}
