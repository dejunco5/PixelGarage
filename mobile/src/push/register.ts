// Registers this device's native push token with the backend so the signed-in
// user can receive push notifications (new followers, reactions, hunt progress,
// and every other in-app alert). No-op on web and on devices without push
// support (Expo Go / simulators). Safe to call on every app open — tokens
// rotate and the backend upserts.
import { Platform } from "react-native";
import * as Notifications from "expo-notifications";
import * as Device from "expo-device";

import { api } from "@/src/api/client";

export async function registerForPush(): Promise<void> {
  if (Platform.OS === "web") return;
  if (!Device.isDevice) return;
  try {
    const current = await Notifications.getPermissionsAsync();
    let status = current.status;
    if (status !== "granted" && current.canAskAgain) {
      const req = await Notifications.requestPermissionsAsync();
      status = req.status;
    }
    if (status !== "granted") return;
    const tokenResp = await Notifications.getDevicePushTokenAsync();
    await api.post("/register-push", {
      platform: Platform.OS,
      device_token: tokenResp.data,
    });
  } catch {
    // Non-blocking: push is best-effort and only delivers on real builds.
  }
}
