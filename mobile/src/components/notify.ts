import { Alert, Platform } from "react-native";

export function notifyError(message?: string) {
  const msg = message || "Something went wrong. Please try again.";
  if (Platform.OS === "web") {
    if (typeof window !== "undefined") window.alert(msg);
    return;
  }
  Alert.alert("Oops", msg);
}

export function notify(title: string, message?: string) {
  if (Platform.OS === "web") {
    if (typeof window !== "undefined") window.alert(message ? `${title}\n\n${message}` : title);
    return;
  }
  Alert.alert(title, message);
}

export function confirmAction(title: string, message: string, onConfirm: () => void, destructive = false) {
  if (Platform.OS === "web") {
    if (typeof window !== "undefined" && window.confirm(`${title}\n\n${message}`)) onConfirm();
    return;
  }
  Alert.alert(title, message, [
    { text: "Cancel", style: "cancel" },
    { text: destructive ? "Delete" : "OK", style: destructive ? "destructive" : "default", onPress: onConfirm },
  ]);
}
