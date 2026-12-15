import { MapPin, Settings2, User } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";

// Shared building blocks for the vehicle, route and event info pages (Phase 10, REQ-110..115).
// Order on every page: media → title block → main actions → content sections → people → comments → manage.

export const INFO_ACTION_CLASS =
  "btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:pointer-events-none disabled:opacity-50";

export function InfoTitle({ testid, children }) {
  return (
    <h1 data-testid={testid} className="font-fredoka text-3xl font-bold leading-tight tracking-tight text-foreground sm:text-4xl">
      {children}
    </h1>
  );
}

// One details line: icon + one statement (Nunito sm). `sub` = the muted line under it.
export function InfoDetail({ icon: Icon, testid, sub, children }) {
  return (
    <p data-testid={testid} className={sub ? "pl-6 font-nunito text-xs text-muted-foreground" : "flex items-start gap-2 font-nunito text-sm text-foreground/85"}>
      {Icon && <Icon className="mt-0.5 h-4 w-4 shrink-0 text-primary" />}
      {sub ? children : <span className="min-w-0">{children}</span>}
    </p>
  );
}

export function InfoDetails({ children, className = "mt-2" }) {
  return <div className={`space-y-1.5 ${className}`}>{children}</div>;
}

const PILL_TONES = {
  muted: "border-border bg-muted text-muted-foreground",
  primary: "border-primary/50 bg-primary/10 text-primary",
  route: "border-[hsl(var(--route-pin))]/50 bg-[hsl(var(--route-pin))]/10 text-[hsl(var(--route-pin))]",
};

// One pill style for every info page; pass onClick to make it a button.
export function InfoPill({ icon: Icon, tone = "muted", testid, onClick, title, children }) {
  const cls = `inline-flex items-center gap-1 rounded-full border-2 px-2.5 py-0.5 font-fredoka text-xs font-semibold ${PILL_TONES[tone]}`;
  const body = <>{Icon && <Icon className="h-3.5 w-3.5" />}{children}</>;
  return onClick ? (
    <button type="button" data-testid={testid} onClick={onClick} title={title}
      className={`${cls} transition-transform hover:-translate-y-0.5 active:scale-95`}>{body}</button>
  ) : <span data-testid={testid} className={cls}>{body}</span>;
}

export function InfoPills({ testid, children }) {
  return <div data-testid={testid} className="mt-3 flex flex-wrap items-center gap-2">{children}</div>;
}

export function InfoActions({ testid, children }) {
  return <div data-testid={testid} className="mt-5 flex flex-wrap items-center gap-2">{children}</div>;
}

// "View on map" — the same button on every info page (routes keep their short "Map" label).
export function ViewOnMapButton({ testid, onClick, label = "View on map" }) {
  return (
    <button type="button" data-testid={testid} onClick={onClick} className={INFO_ACTION_CLASS}>
      <MapPin className="h-4 w-4 text-primary" /> {label}
    </button>
  );
}

// Content section with the shared heading (icon + sentence-case title).
export function InfoSection({ icon: Icon, title, testid, sectionRef, children }) {
  return (
    <section ref={sectionRef} data-testid={testid} className="mt-10">
      <h2 className="mb-3 flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
        {Icon && <Icon className="h-5 w-5 text-primary" />}
        {title}
      </h2>
      {children}
    </section>
  );
}

// People row: "Spotted by / Driven by / Hosted by" + avatar + name (opens the profile), hearts on the right.
export function PeopleRow({ label, credit, hearts, testid = "info-people" }) {
  return (
    <div data-testid={testid} className="mt-10 flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-border pt-6">
      {credit ? <PersonCredit label={label} {...credit} /> : <span />}
      {hearts}
    </div>
  );
}

function PersonCredit({ label, testid, name, picture, frame, onOpen }) {
  return (
    <button type="button" data-testid={testid} onClick={onOpen} disabled={!onOpen}
      title={onOpen ? "View profile" : undefined} className="flex min-w-0 items-center gap-2.5 text-left disabled:cursor-default">
      {picture ? (
        <img src={mediaUrl(picture)} alt="" className={`h-9 w-9 shrink-0 rounded-full object-cover ${FRAME_CLASS[frame] || ""}`} />
      ) : (
        <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[frame] || ""}`}>
          <User className="h-4 w-4" />
        </span>
      )}
      <span className="min-w-0">
        <span className="block font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">{label}</span>
        <span className={`block truncate font-fredoka text-sm font-semibold text-foreground ${onOpen ? "hover:text-primary" : ""}`}>{name || "Anon"}</span>
      </span>
    </button>
  );
}

// Manage: creator tools (visibility, owned, Edit, Delete) or Report / Delete (admin) for others.
export function ManageSection({ testid, children }) {
  return (
    <section data-testid={testid} className="mt-8 border-t-2 border-dashed border-border pt-6">
      <h2 className="mb-3 flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
        <Settings2 className="h-5 w-5 text-primary" /> Manage
      </h2>
      {children}
    </section>
  );
}

export function ManageButtons({ children }) {
  return <div className="mt-4 flex flex-wrap items-center gap-2 first:mt-0">{children}</div>;
}
