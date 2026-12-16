import { useEffect, useState } from "react";
import { MessageCircle } from "lucide-react";

// Small comment count for card footers (hidden when zero). Stays live: CommentsSection
// broadcasts "pg:comments-changed" whenever a thread loads or a comment is posted/removed.
export default function CommentCount({ count, targetType, targetId, testid, wrapClassName }) {
  const [n, setN] = useState(count || 0);
  useEffect(() => setN(count || 0), [count]);
  useEffect(() => {
    const on = (e) => {
      const d = e.detail || {};
      if (d.targetType === targetType && d.targetId === targetId) setN(d.count);
    };
    window.addEventListener("pg:comments-changed", on);
    return () => window.removeEventListener("pg:comments-changed", on);
  }, [targetType, targetId]);
  if (!n) return null;
  const el = (
    <span data-testid={testid} title={`${n} comment${n === 1 ? "" : "s"}`} className="flex items-center gap-1 font-data text-body text-muted-foreground">
      <MessageCircle className="icon-sm" /> {n}
    </span>
  );
  return wrapClassName ? <div className={wrapClassName}>{el}</div> : el;
}
