import { useEffect, useState } from "react";
import { Award, Sparkles } from "lucide-react";
import BadgeCard from "@/components/BadgeCard";
import BadgeDetailDialog from "@/components/BadgeDetailDialog";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription,
} from "@/components/ui/drawer";
import { useIsMobile } from "@/hooks/useIsMobile";

export default function BadgeVault({ open, onOpenChange, badges, recentIds = [], focusId = null }) {
  const isMobile = useIsMobile();
  const recentSet = new Set(recentIds);
  const [selected, setSelected] = useState(null);

  // Deep-link from a badge notification: scroll the badge into center + flash it.
  useEffect(() => {
    if (!open || !focusId) return;
    const t = setTimeout(() => {
      const el = document.querySelector(`[data-testid="badge-${focusId}"]`);
      if (!el) return;
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      el.classList.add("card-focus-highlight");
      setTimeout(() => el.classList.remove("card-focus-highlight"), 2600);
    }, 450);
    return () => clearTimeout(t);
  }, [open, focusId]);
  // Only surface recently-unlocked badges that are actually earned.
  const recent = badges.filter((b) => recentSet.has(b.id) && b.earned);
  // Earned badges first (order preserved within each group), unearned stay a mystery.
  const sorted = [...badges].sort((a, b) => Number(b.earned) - Number(a.earned));
  const earnedCount = badges.filter((b) => b.earned).length;

  const title = "Badge Vault";
  const subtitle = `${earnedCount} of ${badges.length} unlocked. Keep scanning and driving to uncover the rest!`;

  const content = (
    <>
      {recent.length > 0 && (
        <div data-testid="recently-unlocked" className="pt-1">
          <div className="mb-2 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            <span className="font-vt323 text-lg uppercase tracking-widest text-primary">
              Recently unlocked
            </span>
          </div>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
            {recent.map((b) => (
              <BadgeCard key={`recent-${b.id}`} badge={b} isNew onSelect={setSelected} />
            ))}
          </div>
          <div className="mt-5 border-t border-dashed border-border" />
        </div>
      )}

      <div data-testid="badge-grid" className="grid grid-cols-2 gap-4 pt-2 sm:grid-cols-3">
        {sorted.map((b) => (
          <BadgeCard key={b.id} badge={b} mystery onSelect={setSelected} />
        ))}
      </div>
      <BadgeDetailDialog
        badge={selected}
        open={!!selected}
        onOpenChange={(o) => !o && setSelected(null)}
        isMobile={isMobile}
      />
    </>
  );

  if (isMobile) {
    return (
      <Drawer open={open} onOpenChange={onOpenChange}>
        <DrawerContent data-no-ptr data-testid="badge-vault-overlay" className="max-h-[88dvh] font-nunito">
          <DrawerHeader className="px-4 pb-2 pt-0 text-left">
            <DrawerTitle className="flex items-center gap-2 font-fredoka text-2xl">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/15 text-primary">
                <Award className="h-5 w-5" />
              </span>
              {title}
            </DrawerTitle>
            <DrawerDescription className="font-nunito text-sm">{subtitle}</DrawerDescription>
          </DrawerHeader>
          <div data-no-ptr className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pb-8">{content}</div>
        </DrawerContent>
      </Drawer>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        data-testid="badge-vault-overlay"
        className="flex max-h-[85vh] flex-col gap-0 overflow-hidden rounded-2xl border-2 border-border p-0 sm:max-w-2xl"
      >
        <DialogHeader className="px-6 pb-4 pt-6">
          <DialogTitle className="flex items-center gap-2 font-fredoka text-2xl">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <Award className="h-5 w-5" />
            </span>
            {title}
          </DialogTitle>
          <DialogDescription className="font-nunito text-sm">{subtitle}</DialogDescription>
        </DialogHeader>
        <div className="overflow-y-auto px-6 pb-6">{content}</div>
      </DialogContent>
    </Dialog>
  );
}
