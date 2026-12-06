import * as ImagePicker from "expo-image-picker";
import { Linking } from "react-native";
import { notify } from "@/src/components/notify";

export type PickedImage = { uri: string; base64: string };

async function ensure(
  getPerm: () => Promise<ImagePicker.PermissionResponse>,
  reqPerm: () => Promise<ImagePicker.PermissionResponse>,
  rationale: string,
): Promise<boolean> {
  const current = await getPerm();
  if (current.granted) return true;
  if (current.canAskAgain) {
    notify("Permission needed", rationale);
    const res = await reqPerm();
    if (res.granted) return true;
    if (!res.canAskAgain) {
      notify("Enable access", "Please enable access in Settings to continue.", );
      Linking.openSettings().catch(() => {});
    }
    return false;
  }
  notify("Enable access", "Access was turned off. Open Settings to enable it.");
  Linking.openSettings().catch(() => {});
  return false;
}

export async function takePhoto(): Promise<PickedImage | null> {
  const ok = await ensure(
    ImagePicker.getCameraPermissionsAsync,
    ImagePicker.requestCameraPermissionsAsync,
    "PixelGarage uses your camera to capture the car you've spotted.",
  );
  if (!ok) return null;
  const result = await ImagePicker.launchCameraAsync({
    mediaTypes: "images",
    quality: 0.6,
    base64: true,
    allowsEditing: true,
    aspect: [4, 3],
  });
  if (result.canceled || !result.assets?.[0]?.base64) return null;
  return { uri: result.assets[0].uri, base64: result.assets[0].base64 };
}

export async function pickFromLibrary(): Promise<PickedImage | null> {
  const ok = await ensure(
    ImagePicker.getMediaLibraryPermissionsAsync,
    ImagePicker.requestMediaLibraryPermissionsAsync,
    "PixelGarage needs access to your photos to pick a car image.",
  );
  if (!ok) return null;
  const result = await ImagePicker.launchImageLibraryAsync({
    mediaTypes: "images",
    quality: 0.6,
    base64: true,
    allowsEditing: true,
    aspect: [4, 3],
  });
  if (result.canceled || !result.assets?.[0]?.base64) return null;
  return { uri: result.assets[0].uri, base64: result.assets[0].base64 };
}
