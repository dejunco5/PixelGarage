import { Platform, Alert, Linking } from "react-native";
import { captureRef } from "react-native-view-shot";
import * as Sharing from "expo-sharing";
import * as MediaLibrary from "expo-media-library";
import { notify, notifyError } from "@/src/components/notify";

async function saveToPhotos(uri: string) {
  try {
    const perm = await MediaLibrary.getPermissionsAsync();
    let granted = perm.granted;
    if (!granted && perm.canAskAgain) granted = (await MediaLibrary.requestPermissionsAsync()).granted;
    if (!granted) {
      notify("Photos access needed", "Enable photo access in Settings to save your card.");
      Linking.openSettings().catch(() => {});
      return;
    }
    await MediaLibrary.saveToLibraryAsync(uri);
    notify("Saved", "Your card is in your Photos.");
  } catch (e: any) {
    notifyError(e?.message || "Could not save the image.");
  }
}

// Capture a view and let the member share it (Instagram, Messages…) or save it
// to their camera roll. Native-only — the web preview shows an info message.
export async function shareViewRef(ref: any, message?: string) {
  if (Platform.OS === "web") {
    notify("Open on your phone", "Sharing and saving cards works in the mobile app.");
    return;
  }
  let uri: string;
  try {
    uri = await captureRef(ref, { format: "png", quality: 1, result: "tmpfile" });
  } catch (e: any) {
    notifyError(e?.message || "Could not create the share image.");
    return;
  }
  Alert.alert(message || "Share card", undefined, [
    {
      text: "Share…",
      onPress: async () => {
        if (await Sharing.isAvailableAsync()) {
          Sharing.shareAsync(uri, { mimeType: "image/png", dialogTitle: message, UTI: "public.png" }).catch(() => {});
        } else {
          saveToPhotos(uri);
        }
      },
    },
    { text: "Save to Photos", onPress: () => saveToPhotos(uri) },
    { text: "Cancel", style: "cancel" },
  ]);
}
