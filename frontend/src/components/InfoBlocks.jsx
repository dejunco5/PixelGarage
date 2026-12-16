import CommentsSection from "@/components/CommentsSection";
import { MapPin, Settings2, User } from "lucide-react";
import { Link } from "react-router-dom";
import { mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";

// The one dotted divider style on info pages (people row, Manage, comments): 2px dashed, border colour.
const INFO_DIVIDER = "border-dashed border-border";
export const INFO_DIVIDER_TOP = `border-t-2 ${INFO_DIVIDER}`;
export const INFO_DIVIDER_BOTTOM = `border-b-2 ${INFO_DIVIDER}`;

// Shared building blocks for the vehicle, route and event info pages (Phase 10, REQ-110..115).
// Order on every page: media → people (credit + hearts) → title block → main actions → content sections → comments → manage
// (creator tools incl. Share: Share buttons are creator-only and live in Manage).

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
// Clickable place (or other link) inside a details line: line colour, primary + underline on hover.
export const INFO_LINK_CLASS = "cursor-pointer hover:text-primary hover:underline";
// Dates inside details lines (RelativeDate toggles relative/absolute on click): the secondary accent.
export const INFO_DATE_CLASS = "text-secondary hover:text-foreground";
// Small icon inside line text (e.g. the place pin): inline, nudged onto the text's centre line, so date · pin · place
// share one line with the row icon — also when the line wraps (no inline-flex box shifting the baseline).
export const INFO_INLINE_ICON_CLASS = "mr-1 inline-block h-3.5 w-3.5 shrink-0 align-[-0.15em] text-primary";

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
  secondary: "border-secondary/50 bg-secondary/10 text-secondary",  // the Scanned pill look (route source pill)
};

// Pill shape shared by InfoPill, KindPills and ScannedTag; `sm` is the card size.
export const PILL_BASE = "inline-flex shrink-0 items-center gap-1 rounded-full border-2 font-fredoka font-semibold";
export const PILL_SIZE = { md: "px-2.5 py-0.5 text-xs", sm: "px-2 py-0.5 text-[11px]" };
export const PILL_ICON = { md: "h-3.5 w-3.5", sm: "h-3 w-3" };

// One pill style for every info page and card; pass onClick to make it a button.
export function InfoPill({ icon: Icon, tone = "muted", size = "md", testid, onClick, title, children }) {
  const cls = `${PILL_BASE} ${PILL_SIZE[size]} ${PILL_TONES[tone]}`;
  const body = <>{Icon && <Icon className={PILL_ICON[size]} />}{children}</>;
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
    <section ref={sectionRef} data-testid={testid} className="mt-10 min-w-0">
      <h2 className="mb-3 flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
        {Icon && <Icon className="h-5 w-5 text-primary" />}
        {title}
      </h2>
      {children}
    </section>
  );
}

// Type line under the title ("CAR · TOY · 1967"): same on info pages and cards.
export const TYPE_LINE_CLASS = "font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground";

// One spec cell (vehicle Specs and encyclopedia Specs); `estimated` adds the muted tag.
export function InfoSpec({ label, value, testid, icon: Icon, accent, estimated }) {
  const slug = String(label).toLowerCase().replace(/[^a-z0-9]+/g, "-");
  return (
    <div data-testid={testid}
      className={`card-cozy relative p-3 ${Icon ? "pr-9" : ""} ${accent ? "border-primary border-l-4 ring-2 ring-primary/25" : ""}`}>
      {Icon && <Icon data-testid={testid ? `${testid}-icon` : undefined} className="absolute right-3 top-3 h-4 w-4 text-primary/90" />}
      <p className="font-vt323 text-[14px] uppercase tracking-wider text-primary">{label}</p>
      <p className="mt-1 font-fredoka text-sm font-semibold text-foreground">
        {value}
        {estimated && <span data-testid={`spec-estimated-${slug}`} className="ml-1.5 font-nunito text-[11px] font-normal text-muted-foreground">estimated</span>}
      </p>
    </div>
  );
}

// People row, right under the media (first on the page when there is none): "Spotted by / Driven by / Hosted by"
// + avatar + name (opens the profile), hearts on the right.
export function PeopleRow({ label, credit, hearts, testid = "info-people" }) {
  return (
    <div data-testid={testid} className={`mt-4 flex flex-wrap items-center justify-between gap-3 pb-4 first:mt-0 ${INFO_DIVIDER_BOTTOM}`}>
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
    <section data-testid={testid} className={`mt-8 pt-6 ${INFO_DIVIDER_TOP}`}>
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

// ---- Card variants (Phase 13): the same blocks sized for cards.
// Card order: media → title (+ type line) → details lines → pills → footer (credit · comments · hearts).

// Standard two-tone vehicle name: make in the normal colour, model in the primary accent.
// Inline — put it inside CardTitle / InfoTitle / a CompactCard `title` so the header font comes from there.
export function VehicleTitle({ make, model, modelClassName = "text-primary" }) {
  return <>{make}{make && model ? " " : ""}{model && <span className={modelClassName}>{model}</span>}</>;
}

export function CardTitle({ testid, truncate = false, small = false, children }) {
  return (
    <h3 data-testid={testid}
      className={`font-fredoka font-bold leading-tight text-foreground ${small ? "text-sm" : "text-base"} ${truncate ? "truncate" : ""}`}>
      {children}
    </h3>
  );
}

// Card details line: icon + one statement (Nunito xs); `sub` = the muted line under it. Long text truncates.
export function CardDetail({ icon: Icon, testid, sub, children }) {
  if (sub) return <p data-testid={testid} className="truncate pl-5 font-nunito text-[11px] text-muted-foreground">{children}</p>;
  return (
    <p data-testid={testid} className="flex min-w-0 items-center gap-1.5 font-nunito text-xs text-foreground/80">
      {Icon && <Icon className="h-3.5 w-3.5 shrink-0 text-primary" />}
      <span className="min-w-0 truncate">{children}</span>
    </p>
  );
}

export function CardDetails({ testid, children }) {
  return <div data-testid={testid} className="min-w-0 space-y-1">{children}</div>;
}

export function CardPills({ testid, children }) {
  return <div data-testid={testid} className="flex flex-wrap items-center gap-1.5">{children}</div>;
}

// Footer: credit on the left, counts/actions on the right.
export function CardFooter({ testid, children }) {
  return (
    <div data-testid={testid} className="mt-auto flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2">
      {children}
    </div>
  );
}

export const CARD_ACTION_CLASS = "btn-ghost-cozy flex items-center gap-1.5 px-3 py-1 text-xs";

// Card person: small avatar + label ("Spotted by / Driven by / Hosted by") + name. Static; CardCredit wraps it in a button.
export function CardPerson({ label, name, picture, frame, linked = false }) {
  return (
    <>
      {picture ? (
        <img src={mediaUrl(picture)} alt="" className={`h-6 w-6 shrink-0 rounded-full object-cover ${FRAME_CLASS[frame] || ""}`} />
      ) : (
        <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[frame] || ""}`}>
          <User className="h-3.5 w-3.5" />
        </span>
      )}
      <span className="min-w-0">
        {label && <span className="block font-vt323 text-[10px] uppercase leading-none tracking-widest text-muted-foreground">{label}</span>}
        <span className={`block truncate font-fredoka text-xs font-semibold text-foreground ${linked ? "hover:text-primary" : ""}`}>{name || "Anon"}</span>
      </span>
    </>
  );
}

// Compact vehicle card (Similar vehicles, Spotted in the community): thumbnail, title, details lines.
export function CompactCard({ testid, to, onClick, thumb, title, children, className = "", ...rest }) {
  const cls = `card-cozy flex min-w-0 flex-col overflow-hidden p-0 text-left transition-transform duration-150 hover:-translate-y-0.5 ${className}`;
  const body = (
    <>
      <span className="relative block aspect-video w-full overflow-hidden bg-muted">{thumb}</span>
      <span className="flex min-w-0 flex-col gap-1 p-2.5">
        <CardTitle small truncate>{title}</CardTitle>
        {children}
      </span>
    </>
  );
  return to
    ? <Link to={to} data-testid={testid} className={cls} {...rest}>{body}</Link>
    : <button type="button" data-testid={testid} onClick={onClick} className={cls} {...rest}>{body}</button>;
}

export const COMPACT_GRID_CLASS = "grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4";
// Horizontal scroll row of compact cards (Discover: Hall of fame, Most discussed); each card is COMPACT_ROW_ITEM wide.
export const COMPACT_ROW_CLASS = "-mx-1 flex gap-3 overflow-x-auto px-1 pb-2";
export const COMPACT_ROW_ITEM = "w-36 shrink-0";

// Comments slot on info pages: the shared divider sits directly above the comments (only rendered with them).
export function InfoComments(props) {
  return (
    <div data-testid="info-comments-divider" className={`mt-8 pt-6 ${INFO_DIVIDER_TOP}`}>
      <CommentsSection {...props} />
    </div>
  );
}
