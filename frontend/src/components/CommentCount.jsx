import { MessageCircle } from "lucide-react";

// Small comment count for card footers (hidden when there are none).
export default function CommentCount({ count, testid }) {
  if (!count) return null;
  return (
    <span data-testid={testid} title={`${count} comment${count === 1 ? "" : "s"}`} className="flex items-center gap-1 font-vt323 text-[13px] text-muted-foreground">
      <MessageCircle className="h-3.5 w-3.5" /> {count}
    </span>
  );
}
