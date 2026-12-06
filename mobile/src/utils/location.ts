import * as Location from "expo-location";
import { Linking } from "react-native";
import { notify } from "@/src/components/notify";

// Ensure foreground location permission, contextually, with graceful denial.
export async function ensureLocation(): Promise<boolean> {
  const current = await Location.getForegroundPermissionsAsync();
  if (current.granted) return true;
  if (current.canAskAgain) {
    const res = await Location.requestForegroundPermissionsAsync();
    if (res.granted) return true;
    if (!res.canAskAgain) {
      notify("Location needed", "Enable location in Settings so PixelGarage can record your drive.");
      Linking.openSettings().catch(() => {});
    }
    return false;
  }
  notify("Location needed", "Location is turned off. Open Settings to enable it for PixelGarage.");
  Linking.openSettings().catch(() => {});
  return false;
}

export async function getCurrentPosition(): Promise<{ lat: number; lng: number } | null> {
  const ok = await ensureLocation();
  if (!ok) return null;
  try {
    const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
    return { lat: pos.coords.latitude, lng: pos.coords.longitude };
  } catch {
    return null;
  }
}

export { Location };
