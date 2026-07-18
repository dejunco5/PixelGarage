import { useEffect, useState } from "react";
import { Loader2, Check, Share2, ExternalLink } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { shareGarage } from "@/lib/share";
import { useAuth } from "@/context/AuthContext";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";

const MAX = 6;

export function ShareGarageDialog({ open, onOpenChange }) {
  const { user } = useAuth();
  const [items, setItems] = useState(null);
  const [selected, setSelected] = useState([]);
  const [sharing, setSharing] = useState(false);

  useEffect(() => {
    if (!open) return;
    setItems(null);
    setSelected([]);
    api
      .get("/garage/shareable")
      .then(({ data }) => setItems(data))
      .catch(() => setItems([]));
  }, [open]);

  const toggle = (id) => {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= MAX) {
        toast.info(`You can pick up to ${MAX} sprites.`);
        return prev;
      }
      return [...prev, id];
    });
  };

  const doShare = async () => {
    if (!selected.length) return;
    setSharing(true);
    const pageUrl = await shareGarage(selected, { ownerName: user?.name });
    setSharing(false);
    if (pageUrl) onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        data-testid="share-garage-dialog"
        className="max-w-2xl gap-0 overflow-hidden p-0"
      >
        <DialogHeader className="border-b-2 border-border/60 p-5">
          <DialogTitle className="font-fredoka text-2xl">Share your garage</DialogTitle>
          <DialogDescription className="font-nunito">
            Hand-pick up to {MAX} sprites for a shareable collage card.
          </DialogDescription>
        </DialogHeader>

        <div className="max-h-[52vh] overflow-y-auto p-5">
          {items === null ? (
            <div className="flex justify-center py-12">
              <Loader2 className="h-7 w-7 animate-spin text-primary" />
            </div>
          ) : items.length === 0 ? (
            <p
              data-testid="share-garage-empty"
              className="py-10 text-center font-nunito text-sm text-muted-foreground"
            >
              You don't have any pixel sprites yet. Scan a vehicle to get started!
            </p>
          ) : (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {items.map((it) => {
                const isSel = selected.includes(it.id);
                const order = selected.indexOf(it.id) + 1;
                return (
                  <button
                    key={it.id}
                    type="button"
                    data-testid={`share-pick-${it.id}`}
                    onClick={() => toggle(it.id)}
                    className={`group relative rounded-2xl border-2 p-2 text-left transition-all ${
                      isSel
                        ? "border-primary bg-primary/10 shadow-[0_0_0_2px_hsl(var(--primary))]"
                        : "border-border bg-card hover:border-primary/50"
                    }`}
                  >
                    <div className="flex aspect-square items-center justify-center overflow-hidden rounded-xl bg-muted">
                      <img
                        src={it.sprite_image}
                        alt={`${it.make} ${it.model}`}
                        className="h-full w-full object-contain"
                      />
                    </div>
                    <p className="mt-2 truncate font-fredoka text-sm font-semibold text-foreground">
                      {it.make} {it.model}
                    </p>
                    <span
                      className={`absolute right-3 top-3 flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold transition-all ${
                        isSel
                          ? "bg-primary text-primary-foreground"
                          : "bg-background/80 text-transparent group-hover:text-muted-foreground"
                      }`}
                    >
                      {isSel ? order : <Check className="h-3.5 w-3.5" />}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div className="flex items-center justify-between gap-3 border-t-2 border-border/60 p-5">
          <span className="font-vt323 text-base uppercase tracking-wider text-muted-foreground">
            {selected.length}/{MAX} selected
          </span>
          <button
            type="button"
            data-testid="share-garage-confirm"
            disabled={!selected.length || sharing}
            onClick={doShare}
            className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5 disabled:opacity-50"
          >
            {sharing ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Share2 className="h-4 w-4" />
            )}
            Create & share link
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

export default ShareGarageDialog;
