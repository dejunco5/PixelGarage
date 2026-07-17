import { toast } from "sonner";
import { celebrate } from "@/lib/badges";
import { refreshNotifications } from "@/lib/notifications";

export const QUESTS_REFRESH_EVENT = "quests:refresh";

// Celebrate freshly-completed daily quests: confetti + toast, then nudge any
// mounted DailyQuests cards to refetch their state.
export function announceQuests(completed) {
  if (!completed || !completed.length) return;
  celebrate();
  const title =
    completed.length === 1
      ? "Daily quest complete!"
      : `${completed.length} daily quests complete!`;
  toast.success(title, {
    description: completed.map((q) => q.text).join(" · "),
    duration: 6000,
  });
  try {
    window.dispatchEvent(new Event(QUESTS_REFRESH_EVENT));
  } catch {
    /* ignore */
  }
  refreshNotifications();
}
