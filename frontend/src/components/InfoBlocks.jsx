import CommentsSection from "@/components/CommentsSection";
import { SectionHeading } from "@/components/SectionHeading";
import { MapPin, Settings2, User } from "lucide-react";
import { Link } from "react-router-dom";
import { mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import ScrollRow from "@/components/ScrollRow";

// The one dotted divider style on info pages (people row, Manage, comments): 2px dashed, border colour.
const INFO_DIVIDER = "border-dashed border-border";
export const INFO_DIVIDER_TOP = `border-t-2 ${INFO_DIVIDER}`;
export const INFO_DIVIDER_BOTTOM = `border-b-2 ${INFO_DIVIDER}`;

// Shared building blocks for the vehicle, route and event info pages (Phase 10, REQ-110..115).
// Order on every page: media → people (credit + hearts) → title block → main actions → content sections → comments → manage
// (creator tools incl. Share: Share buttons are creator-only and live in Manage).

export const INFO_ACTION_CLASS =
  "btn-ghost-cozy btn-md disabled:pointer-events-none disabled:opacity-50";

export function InfoTitle({ testid, children }) {
  return (
    <h1 data-testid={testid} className="font-fredoka text-page font-bold leading-tight tracking-tight text-foreground">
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
    <p data-testid={testid} className={sub ? "pl-6 font-nunito text-detail text-muted-foreground" : "flex items-start gap-2 font-nunito text-body text-foreground/85"}>
      {Icon && <Icon className="mt-0.5 icon-md shrink-0 text-muted-foreground" />}
      {sub ? children : <span className="min-w-0">{children}</span>}
    </p>
  );
}

// Inline link inside a detail line (standard link style); plain text when `onOpen` is missing.
export function InfoLink({ onOpen, title, testid, children }) {
  if (!onOpen) return <span data-testid={testid}>{children}</span>;
  const open = (e) => { e.stopPropagation(); onOpen(); };
  return (
    <span role="button" tabIndex={0} data-testid={testid} title={title} onClick={open} className={INFO_LINK_CLASS}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(e); } }}>{children}</span>
  );
}

// The place on an info page's date · place line: inline pin + name, opens the map when `onOpen` is given.
export function InfoPlace({ onOpen, title, testid, children }) {
  return <InfoLink onOpen={onOpen} title={title} testid={testid}><MapPin className={INFO_INLINE_ICON_CLASS} />{children}</InfoLink>;
}

// "A, B and C" for inline lists of links.
export function joinNodes(nodes) {
  return nodes.map((n, i) => <span key={i}>{i > 0 && (i === nodes.length - 1 ? " and " : ", ")}{n}</span>);
}

export function InfoDetails({ children, className = "mt-2" }) {
  return <div className={`space-y-1.5 ${className}`}>{children}</div>;
}

const PILL_TONES = {
  muted: "border-border bg-muted text-muted-foreground",
  primary: "border-primary/50 bg-primary/10 text-primary",
  route: "border-primary/50 bg-primary/10 text-primary",  // routes share the main colour since the pin variables retired
  secondary: "border-secondary/50 bg-secondary/10 text-secondary",  // the Scanned pill look (route source pill)
};

// Pill shape shared by InfoPill, KindPills and ScannedTag; `sm` is the card size.
export const PILL_BASE = "inline-flex max-w-full shrink-0 items-center gap-1 rounded-full border-2 font-data";
export const PILL_SIZE = { md: "px-2.5 py-0.5 text-detail", sm: "px-2 py-0.5 text-fine" };
export const PILL_ICON = { md: "icon-sm", sm: "icon-sm" };

// One pill style for every info page and card; pass onClick to make it a button.
export function InfoPill({ icon: Icon, tone = "muted", size = "md", testid, onClick, title, children }) {
  const cls = `${PILL_BASE} ${PILL_SIZE[size]} ${PILL_TONES[tone]}`;
  // The icon never shrinks and long labels wrap only between words (REQ-349, landmark categories at 320 px).
  const body = <>{Icon && <Icon className={`${PILL_ICON[size]} shrink-0`} />}<span className="min-w-0 break-normal">{children}</span></>;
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
      <MapPin className="icon-md text-primary" /> {label}
    </button>
  );
}

// Content section with the shared heading (icon + sentence-case title).
export function InfoSection({ icon: Icon, title, testid, sectionRef, children }) {
  return (
    <section ref={sectionRef} data-testid={testid} className="mt-10 min-w-0">
      <SectionHeading as="h2" Icon={Icon} iconClass="text-muted-foreground" className="mb-3">{title}</SectionHeading>
      {children}
    </section>
  );
}

// Type line under the title ("CAR · TOY · 1967"): same on info pages and cards.
export const TYPE_LINE_CLASS = "font-data text-body text-muted-foreground";

// One spec cell (vehicle Specs and encyclopedia Specs); `estimated` adds the muted tag.
export function InfoSpec({ label, value, testid, icon: Icon, accent, estimated }) {
  const slug = String(label).toLowerCase().replace(/[^a-z0-9]+/g, "-");
  return (
    <div data-testid={testid}
      className={`card-cozy relative p-3 ${Icon ? "pr-9" : ""} ${accent ? "border-primary border-l-4 ring-2 ring-primary/25" : ""}`}>
      {Icon && <Icon data-testid={testid ? `${testid}-icon` : undefined} className="absolute right-3 top-3 icon-lg text-primary/90" />}
      <p className="font-data text-body text-foreground">{label}</p>
      <p className="mt-1 font-fredoka text-body font-semibold text-foreground">
        {value}
        {estimated && <span data-testid={`spec-estimated-${slug}`} className="ml-1.5 font-nunito text-fine font-normal text-muted-foreground">estimated</span>}
      </p>
    </div>
  );
}

// People row, right under the media (first on the page when there is none): "Spotted by / Driven by / Hosted by"
// + avatar + name (opens the profile), hearts on the right.
// `people` (landmarks: who's checked in) takes the credit slot when the item has no creator.
export function PeopleRow({ label, credit, people, hearts, testid = "info-people" }) {
  return (
    <div data-testid={testid} className={`mt-4 flex flex-wrap items-center justify-between gap-3 pb-4 first:mt-0 ${INFO_DIVIDER_BOTTOM}`}>
      {credit ? <PersonCredit label={label} {...credit} /> : people || <span />}
      {hearts}
    </div>
  );
}

export function PersonCredit({ label, testid, name, picture, frame, onOpen }) {
  return (
    <button type="button" data-testid={testid} onClick={onOpen} disabled={!onOpen}
      title={onOpen ? "View profile" : undefined} className="flex min-w-0 items-center gap-2.5 text-left disabled:cursor-default">
      {picture ? (
        <img src={mediaUrl(picture)} alt="" className={`h-9 w-9 shrink-0 rounded-full object-cover ${FRAME_CLASS[frame] || ""}`} />
      ) : (
        <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[frame] || ""}`}>
          <User className="icon-md" />
        </span>
      )}
      <span className="min-w-0">
        <span className="block font-data text-fine text-muted-foreground">{label}</span>
        <span className={`block truncate font-fredoka text-body font-semibold text-foreground ${onOpen ? "hover:text-primary" : ""}`}>{name || "Anon"}</span>
      </span>
    </button>
  );
}

// Manage: creator tools (visibility, owned, Edit, Delete) or Report / Delete (admin) for others.
export function ManageSection({ testid, children }) {
  return (
    <section data-testid={testid} className={`mt-8 pt-6 ${INFO_DIVIDER_TOP}`}>
      <SectionHeading as="h2" Icon={Settings2} iconClass="text-muted-foreground" className="mb-3">Manage</SectionHeading>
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
      className={`font-fredoka font-bold leading-tight text-foreground ${small ? "text-body" : "text-sub"} ${truncate ? "truncate" : ""}`}>
      {children}
    </h3>
  );
}

// Card details line: icon + one statement (Nunito xs); `sub` = the muted line under it. Long text truncates.
// `pin` = the line is a place: the row icon is the place pin in the inline-pin colour (aligned with the other row icons).
export function CardDetail({ icon: Icon, testid, sub, pin = false, children }) {
  if (sub) return <p data-testid={testid} className="truncate pl-5 font-nunito text-fine text-muted-foreground">{children}</p>;
  const RowIcon = pin ? MapPin : Icon;
  return (
    <p data-testid={testid} className="flex min-w-0 items-center gap-1.5 font-nunito text-detail text-foreground/80">
      {RowIcon && <RowIcon className={`icon-sm shrink-0 ${pin ? "text-primary" : "text-muted-foreground"}`} />}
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
// `wrap`: the right-hand group drops under the credit when both can't fit, so the name isn't cut short.
export function CardFooter({ testid, wrap = false, children }) {
  return (
    <div data-testid={testid} className={`mt-auto flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2 ${wrap ? "flex-wrap gap-x-1.5 gap-y-2" : ""}`}>
      {children}
    </div>
  );
}

export const CARD_ACTION_CLASS = "btn-ghost-cozy btn-sm";

// Card person: small avatar + label ("Spotted by / Driven by / Hosted by") + name. Static; CardCredit wraps it in a button.
export function CardPerson({ label, name, picture, frame, linked = false }) {
  return (
    <>
      {picture ? (
        <img src={mediaUrl(picture)} alt="" className={`h-6 w-6 shrink-0 rounded-full object-cover ${FRAME_CLASS[frame] || ""}`} />
      ) : (
        <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-muted text-foreground ${FRAME_CLASS[frame] || ""}`}>
          <User className="icon-sm" />
        </span>
      )}
      <span className="min-w-0">
        {label && <span className="block font-data text-fine leading-none text-muted-foreground">{label}</span>}
        <span className={`block truncate font-fredoka text-detail font-semibold text-foreground ${linked ? "hover:text-primary" : ""}`}>{name || "Anon"}</span>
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
// Horizontal row of compact cards (Hall of Fame, Discover rows, profile rows), with the shared edge fades.
export function CompactRow({ className = "", children, ...rest }) {
  return <ScrollRow fade="background" wrapClassName="-mx-1" className={`flex gap-3 overflow-x-auto px-1 pb-2 ${className}`} {...rest}>{children}</ScrollRow>;
}
export const COMPACT_ROW_ITEM = "w-36 shrink-0";

// Comments slot on info pages: the shared divider sits directly above the comments (only rendered with them).
export function InfoComments(props) {
  return (
    <div data-testid="info-comments-divider" className={`mt-8 pt-6 ${INFO_DIVIDER_TOP}`}>
      <CommentsSection {...props} />
    </div>
  );
}

// Garage Lore style numbered list (Encyclopedia lore, landmark More info): items are [{ key, content, testid? }].
export function LoreList({ items, testid }) {
  return (
    <div data-testid={testid} className="flex flex-col gap-3">
      {items.map((it, i) => (
        <div key={it.key} data-testid={it.testid} className="card-cozy flex gap-3 p-4">
          <span className="data-display leading-none text-foreground">{i + 1}</span>
          <div className="min-w-0 font-nunito text-body leading-relaxed text-foreground">{it.content}</div>
        </div>
      ))}
    </div>
  );
}
