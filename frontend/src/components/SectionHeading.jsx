import { motion, useReducedMotion } from "framer-motion";

// Cozy-retro section header: a Share Tech Mono eyebrow above a Fredoka title with a
// lucide icon. Accent tints the icon with a semantic token only.
export function SectionHeading({ eyebrow, title, Icon, accent = "primary", testid }) {
  const color = accent === "secondary" ? "text-secondary" : "text-primary";
  return (
    <div data-testid={testid} className="flex flex-col gap-0.5">
      <span className="font-vt323 text-[14px] uppercase tracking-widest text-muted-foreground">
        {eyebrow}
      </span>
      <div className="flex items-center gap-2.5">
        {Icon && <Icon className={`h-6 w-6 ${color}`} />}
        <h2 className="font-fredoka text-2xl font-bold text-foreground">{title}</h2>
      </div>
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
