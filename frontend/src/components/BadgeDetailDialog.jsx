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

export default function BadgeDetailDialog({ badge, open, onOpenChange, isMobile }) {
  if (!badge) return null;
  const Icon = badgeIcon(badge.icon);
  const color = tierColor(badge.tier);
  const when = badge.earned_at ? formatUnlocked(badge.earned_at) : null;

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
        <span className="font-vt323 text-sm uppercase tracking-widest" style={{ color }}>
          {badge.tier} tier
        </span>
      </div>
      <p className="font-nunito text-sm leading-relaxed text-muted-foreground">{badge.description}</p>
      <div className="mt-1 w-full rounded-2xl border border-dashed border-border bg-muted/40 px-4 py-3">
        {when ? (
          <>
            <p className="font-vt323 text-xs uppercase tracking-widest text-muted-foreground">Unlocked</p>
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
