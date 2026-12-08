import { useNavigate } from "react-router-dom";
import { Car, Route as RouteIcon, CalendarDays, ChevronRight } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { badgeIcon } from "@/components/BadgeCard";
import { tierColor } from "@/lib/badges";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription,
} from "@/components/ui/drawer";

// Full local date + time, e.g. "Dec 7, 2026 at 11:42 PM". Uses the browser's
// timezone so the unlock time reads in the spotter's local time.
function formatUnlocked(iso) {
  try {
    return new Date(iso).toLocaleString(undefined, {
      year: "numeric", month: "short", day: "numeric",
      hour: "numeric", minute: "2-digit",
    });
  } catch {
    return "";
  }
}

// Deep link to the item that unlocked the badge.
function sourceLink(src) {
  if (!src || !src.id) return null;
  if (src.kind === "vehicle") return `/garage?focus=${src.id}`;
  if (src.kind === "route") return `/routes/${src.id}`;
  if (src.kind === "event") return `/events/${src.id}`;
  return null;
}

const SOURCE_ICON = { vehicle: Car, route: RouteIcon, event: CalendarDays };

function UnlockedBy({ src, onNavigate }) {
  const link = sourceLink(src);
  if (!link) return null;
  const FallbackIcon = SOURCE_ICON[src.kind] || Car;
  const img = src.image ? mediaUrl(src.image) : null;
  return (
    <button
      type="button"
      data-testid="badge-detail-source"
      onClick={() => onNavigate(link)}
      className="mt-1 flex w-full items-center gap-3 rounded-2xl border border-border bg-card px-3 py-2.5 text-left transition-colors hover:bg-muted"
    >
      <div className="flex h-11 w-11 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-border bg-muted text-muted-foreground">
        {img ? (
          <img src={img} alt="" className="h-full w-full object-cover" />
        ) : (
          <FallbackIcon className="h-5 w-5" />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <p className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Unlocked by</p>
        <p className="truncate font-nunito text-sm font-semibold text-foreground">{src.label}</p>
      </div>
      <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
    </button>
  );
}

export default function BadgeDetailDialog({ badge, open, onOpenChange, isMobile }) {
  const navigate = useNavigate();
  if (!badge) return null;
  const Icon = badgeIcon(badge.icon);
  const color = tierColor(badge.tier);
  const when = badge.earned_at ? formatUnlocked(badge.earned_at) : null;

  const go = (link) => {
    onOpenChange(false);
    navigate(link);
  };

  const body = (
    <div data-testid="badge-detail" className="flex flex-col items-center gap-4 px-6 pb-8 pt-2 text-center">
      <div
        className="flex h-24 w-24 items-center justify-center rounded-3xl border-2"
        style={{ borderColor: color, background: `${color}22`, color }}
      >
        <Icon className="h-12 w-12" />
      </div>
      <div className="flex flex-col gap-1">
        <p className="font-vt323 text-3xl uppercase tracking-wider text-foreground">{badge.name}</p>
        <span className="font-vt323 text-[13px] uppercase tracking-widest" style={{ color }}>
          {badge.tier} tier
        </span>
      </div>
      <p className="font-nunito text-sm leading-relaxed text-muted-foreground">{badge.description}</p>
      <div className="mt-1 w-full rounded-2xl border border-dashed border-border bg-muted/40 px-4 py-3">
        {when ? (
          <>
            <p className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Unlocked</p>
            <p data-testid="badge-detail-unlocked" className="font-nunito text-sm font-semibold text-foreground">
              {when}
            </p>
          </>
        ) : (
          <p data-testid="badge-detail-unlocked" className="font-nunito text-sm text-muted-foreground">
            Earned earlier
          </p>
        )}
      </div>
      <UnlockedBy src={badge.source} onNavigate={go} />
    </div>
  );

  if (isMobile) {
    return (
      <Drawer open={open} onOpenChange={onOpenChange}>
        <DrawerContent data-no-ptr data-testid="badge-detail-overlay" className="font-nunito">
          <DrawerHeader className="sr-only">
            <DrawerTitle>{badge.name}</DrawerTitle>
            <DrawerDescription>{badge.description}</DrawerDescription>
          </DrawerHeader>
          {body}
        </DrawerContent>
      </Drawer>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        data-testid="badge-detail-overlay"
        className="max-w-sm rounded-2xl border-2 border-border p-0 pt-6"
      >
        <DialogHeader className="sr-only">
          <DialogTitle>{badge.name}</DialogTitle>
          <DialogDescription>{badge.description}</DialogDescription>
        </DialogHeader>
        {body}
      </DialogContent>
    </Dialog>
  );
}
