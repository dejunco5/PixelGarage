import { Heart } from "lucide-react";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";

// Read-only heart count for card footers; live via the shared reaction store (hearting happens on the info page).
export default function HeartCount({ targetType, targetId, counts, fallback = 0, testid }) {
  const store = useReactionStore();
  const n = (store?.map[reactionKey(targetType, targetId)]?.counts || counts)?.heart ?? fallback ?? 0;
  return (
    <span data-testid={testid} title="Hearts" className="flex items-center gap-1 font-data text-body text-muted-foreground">
      <Heart className="icon-sm" /> {n}
    </span>
  );
}
