import { motion, useReducedMotion } from "framer-motion";
import { kicker } from "@/lib/kickers";

// The one section heading (Phase 18, REQ-213): an optional data-font kicker (from lib/kickers), then the heading with its
// section accent: a small icon tile (`count` sits after the title with the shared heading-count gap) with the dictionary icon, or a thin rule when there's no icon.
export function SectionHeading({ kicker: k, title, children, count, Icon, icon, as: Tag = "h2", iconClass = "text-muted-foreground", testid, className = "" }) {
  const I = Icon || icon;
  return (
    <div data-testid={testid} className={`flex min-w-0 flex-col gap-1 ${className}`}>
      {kicker(k) && <span data-testid={testid ? `${testid}-kicker` : undefined} className="font-data text-detail text-muted-foreground">{kicker(k)}</span>}
      <Tag className="section-heading">
        {I ? (
          <span aria-hidden="true" className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border-2 border-border bg-muted">
            <I className={`icon-sm ${iconClass}`} />
          </span>
        ) : (
          <span aria-hidden="true" className="h-5 w-1 shrink-0 rounded-full bg-foreground/25" />
        )}
        <span className="min-w-0">{title ?? children}</span>
        {count != null && <span data-testid={testid ? `${testid}-count` : undefined} className="heading-count">{count}</span>}
      </Tag>
    </div>
  );
}

// Grouped Home section with a reduced-motion-safe fade/slide-up entrance.
export function RevealSection({ children, delay = 0, className = "", testid }) {
  const reduce = useReducedMotion();
  return (
    <motion.section
      data-testid={testid}
      initial={reduce ? { opacity: 0 } : { opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }}
      transition={{ duration: 0.4, delay, ease: "easeOut" }}
      className={`flex flex-col gap-4 ${className}`}
    >
      {children}
    </motion.section>
  );
}
