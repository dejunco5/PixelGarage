import { useState } from "react";
import { formatWhen } from "@/lib/mapUtils";

// "2 days ago" style; falls back to the full date for anything older than ~a month.
function relative(iso) {
  const d = new Date(iso);
  const s = Math.round((Date.now() - d.getTime()) / 1000);
  if (Number.isNaN(s)) return "";
  if (s < 45) return "just now";
  const m = Math.round(s / 60);
  if (m < 60) return `${m} minute${m === 1 ? "" : "s"} ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} hour${h === 1 ? "" : "s"} ago`;
  const days = Math.round(h / 24);
  if (days < 7) return `${days} day${days === 1 ? "" : "s"} ago`;
  if (days < 30) {
    const w = Math.round(days / 7);
    return `${w} week${w === 1 ? "" : "s"} ago`;
  }
  return formatWhen(iso, { year: true });
}

// Shows a friendly relative time; tap/click to reveal the full date (and it's
// always in the title tooltip). Stops propagation so tapping the date doesn't
// also open the card it sits inside.
export default function RelativeDate({ iso, className = "", testid, dateOnly = false }) {
  const [full, setFull] = useState(false);
  const abs = dateOnly
    ? (() => {
        try {
          return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
        } catch {
          return "";
        }
      })()
    : formatWhen(iso, { year: true });
  const toggle = (e) => {
    e.stopPropagation();
    setFull((v) => !v);
  };
  return (
    <span
      role="button"
      tabIndex={0}
      data-testid={testid}
      title={abs}
      onClick={toggle}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          toggle(e);
        }
      }}
      className={`cursor-pointer ${className}`}
    >
      {full ? abs : relative(iso)}
    </span>
  );
}
