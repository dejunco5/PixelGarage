export const NOTIF_REFRESH_EVENT = "notifications:refresh";

// Ask any mounted NotificationBell to refetch its count + list.
export function refreshNotifications() {
  try {
    window.dispatchEvent(new Event(NOTIF_REFRESH_EVENT));
  } catch {
    /* ignore */
  }
}
