import { Award, Sparkles } from "lucide-react";
import BadgeCard from "@/components/BadgeCard";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";

export default function BadgeVault({ open, onOpenChange, badges, recentIds = [] }) {
  const recentSet = new Set(recentIds);
  // Only surface recently-unlocked badges that are actually earned.
  const recent = badges.filter((b) => recentSet.has(b.id) && b.earned);
  // Earned badges first (order preserved within each group), unearned stay a mystery.
  const sorted = [...badges].sort((a, b) => Number(b.earned) - Number(a.earned));
  const earnedCount = badges.filter((b) => b.earned).length;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        data-testid="badge-vault-overlay"
        className="max-h-[85vh] overflow-y-auto rounded-2xl border-2 border-border sm:max-w-2xl"
      >
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 font-fredoka text-2xl">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <Award className="h-5 w-5" />
            </span>
            Badge Vault
          </DialogTitle>
          <DialogDescription className="font-nunito text-sm">
            {earnedCount} of {badges.length} unlocked. Keep scanning and driving to uncover the rest!
          </DialogDescription>
        </DialogHeader>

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
                <BadgeCard key={`recent-${b.id}`} badge={b} isNew />
              ))}
            </div>
            <div className="mt-5 border-t border-dashed border-border" />
          </div>
        )}

        <div
          data-testid="badge-grid"
          className="grid grid-cols-2 gap-4 pt-2 sm:grid-cols-3"
        >
          {sorted.map((b) => (
            <BadgeCard key={b.id} badge={b} mystery />
          ))}
        </div>
      </DialogContent>
    </Dialog>
  );
}
