import { toast } from "sonner";
import { celebrate, celebrateBig } from "@/lib/badges";
import { refreshNotifications } from "@/lib/notifications";

export const QUESTS_REFRESH_EVENT = "quests:refresh";

// Celebrate freshly-completed daily quests: confetti + toast, then nudge any
// mounted DailyQuests cards to refetch their state. A quest-streak milestone
// (7 or 30 days) triggers a bigger burst + a distinct keepsake-badge toast.
export function announceQuests(completed, streakMilestone = null) {
  const hasCompleted = completed && completed.length;
  if (!hasCompleted && !streakMilestone) return;

  if (streakMilestone) celebrateBig();
  else celebrate();

  if (hasCompleted) {
    const title =
      completed.length === 1
        ? "Daily quest complete!"
        : `${completed.length} daily quests complete!`;
    toast.success(title, {
      description: completed.map((q) => q.text).join(" · "),
      duration: 6000,
    });
  }

  if (streakMilestone) {
    toast.success(`${streakMilestone}-day quest streak!`, {
      description:
        streakMilestone >= 30
          ? "Streak Legend Unlocked — a whole month of daily quests. Incredible!"
          : "Streak Keeper Unlocked — keep the fire alive!",
      duration: 7000,
    });
  }

  try {
    window.dispatchEvent(new Event(QUESTS_REFRESH_EVENT));
  } catch {
    /* ignore */
  }
  refreshNotifications();
}
