import { useEffect, useState } from "react";
import { User } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import { RANK_STYLE } from "@/lib/tier";

// Discover building blocks (Phase 15): one section heading, one sub-heading, one chip, one leaderboard row.
export const DISCOVER_SECTIONS_CLASS = "flex flex-col gap-10"; // the one spacing value between Discover sections
const FLASH = "ring-4 ring-primary/50 ring-offset-2 ring-offset-background";

// A standalone Discover section ("Top upcoming events" heading style). `hideEmpty` hides it (heading
// included) when none of its children rendered anything marked [data-discover-item].
export function DiscoverSection({ icon: Icon, title, testid, sectionRef, flash, hideEmpty, children }) {
  return (
    <section ref={sectionRef} data-testid={testid}
      className={`min-w-0 scroll-mt-[calc(var(--app-header-h)_+_60px)] rounded-2xl transition-shadow duration-500 ${flash ? FLASH : ""} ${
        hideEmpty ? "hidden has-[[data-discover-item]]:block" : ""}`}>
      <h2 className="mb-3 flex items-center gap-2 font-fredoka text-base font-bold text-foreground">
        {Icon && <Icon className="h-4 w-4 text-primary" />} {title}
      </h2>
      <div className="flex flex-col gap-5">{children}</div>
    </section>
  );
}

// Sub-group inside a section (sub-heading + content); `groupRef` / `flash` serve the ?panel= deep links.
export function DiscoverGroup({ icon: Icon, title, testid, groupRef, flash, children }) {
  return (
    <div ref={groupRef} data-testid={testid} data-discover-item=""
      className={`min-w-0 scroll-mt-[calc(var(--app-header-h)_+_60px)] rounded-2xl transition-shadow duration-500 ${flash ? FLASH : ""}`}>
      {title && (
        <h3 className="mb-2 flex items-center gap-1.5 font-vt323 text-[12px] uppercase tracking-widest text-muted-foreground">
          {Icon && <Icon className="h-4 w-4 text-primary" />} {title}
        </h3>
      )}
      {children}
    </div>
  );
}

// One chip style for vibes, traits, vehicle types and the jump bar; `highlight` = the rarest type, `active` = current section.
export function DiscoverChip({ testid, onClick, title, icon: Icon, highlight, active, count, children }) {
  const tone = active ? "border-primary bg-primary text-primary-foreground"
    : highlight ? "border-secondary bg-secondary/15 text-secondary" : "border-primary/40 bg-primary/10 text-primary";
  return (
    <button type="button" data-testid={testid} onClick={onClick} title={title} aria-current={active ? "true" : undefined}
      className={`group flex shrink-0 items-center gap-1.5 rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-transform hover:-translate-y-0.5 ${tone}`}>
      {Icon && <Icon className="h-3.5 w-3.5" />}
      {children}
      {count != null && <span className={`rounded-full px-1.5 font-vt323 text-[11px] ${highlight ? "bg-secondary/20" : "bg-primary/20"}`}>{count}</span>}
    </button>
  );
}

// Sticky shortcut row under the header: one chip per *visible* Discover section, current one highlighted.
// Sections carry scroll-mt (header + this bar), so scrollIntoView lands below both header sizes.
export function DiscoverJumpBar({ sections, panelRef }) {
  const [shown, setShown] = useState("");  // comma-joined testids of the sections on screen
  const [active, setActive] = useState(null);
  useEffect(() => {
    const panel = panelRef.current;
    if (!panel) return undefined;
    const els = () => sections.map((s) => [s, panel.querySelector(`[data-testid="${s.testid}"]`)]).filter(([, el]) => el && el.offsetParent !== null);
    const sync = () => setShown(els().map(([s]) => s.testid).join(","));
    let raf = 0;
    const onScroll = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const line = (parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--app-header-h")) || 64) + 72;
        const list = els();
        let cur = list[0]?.[0].testid ?? null;
        for (const [s, el] of list) if (el.getBoundingClientRect().top <= line) cur = s.testid;
        if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) cur = els().at(-1)?.[0].testid ?? cur;
        setActive(cur);
      });
    };
    const ro = new ResizeObserver(() => { sync(); onScroll(); });  // sections appear / hide as their data loads
    ro.observe(panel);
    sync(); onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { ro.disconnect(); window.removeEventListener("scroll", onScroll); cancelAnimationFrame(raf); };
  }, [sections, panelRef]);
  const visible = sections.filter((s) => shown.split(",").includes(s.testid));
  if (visible.length < 2) return null;
  const jump = (testid) => {
    const el = panelRef.current?.querySelector(`[data-testid="${testid}"]`);
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    el?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  };
  return (
    <nav data-testid="discover-jump-bar" aria-label="Discover sections"
      className="sticky top-[var(--app-header-h)] z-30 bg-background/90 py-2 backdrop-blur-md">
      <div className="-mx-1 flex gap-2 overflow-x-auto px-1">
        {visible.map((s) => (
          <DiscoverChip key={s.testid} testid={`discover-jump-${s.testid.replace("discover-", "")}`} icon={s.icon}
            active={active === s.testid} onClick={() => jump(s.testid)}>{s.label}</DiscoverChip>
        ))}
      </div>
    </nav>
  );
}

// One leaderboard row for the seasonal and the tabbed boards, incl. the pinned "You" row (`me`).
export function LeaderboardRow({ rank, picture, frame, name, value, isMe, me, onClick, testid }) {
  const body = (
    <>
      <span className={`flex h-6 min-w-6 shrink-0 items-center justify-center rounded-full border-2 px-1 font-fredoka text-xs font-bold ${
        me ? "border-primary bg-primary text-primary-foreground" : RANK_STYLE[rank - 1] || "border-border bg-muted text-muted-foreground"}`}>
        {rank}
      </span>
      {picture ? (
        <img src={mediaUrl(picture)} alt="" className={`h-7 w-7 shrink-0 rounded-full object-cover ${FRAME_CLASS[frame] || ""}`} />
      ) : (
        <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[frame] || ""}`}>
          <User className="h-3.5 w-3.5" />
        </span>
      )}
      <span className="min-w-0 flex-1 truncate font-fredoka text-sm font-semibold text-foreground">
        {name}
        {isMe && !me && <span className="ml-1.5 text-primary">(You)</span>}
      </span>
      <span className="shrink-0 font-fredoka text-sm font-bold text-primary">{value}</span>
    </>
  );
  const cls = `flex w-full items-center gap-3 rounded-xl border-2 px-3 py-2 text-left ${
    isMe || me ? "border-primary bg-primary/10" : "border-border bg-card"}`;
  if (me) return <div data-testid={testid} className={cls}>{body}</div>;
  return (
    <button type="button" data-testid={testid} onClick={onClick} disabled={!onClick}
      className={`${cls} transition-transform hover:-translate-y-0.5 disabled:cursor-default`}>
      {body}
    </button>
  );
}
