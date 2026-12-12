import { useEffect, useState } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { Sparkles } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { NoteCard } from "@/pages/WhatsNewPage";

// One-time "What's New" pop-up: the newest release a member hasn't seen yet.
export default function WhatsNewPopup() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [note, setNote] = useState(null);
  const eligible = Boolean(user?.user_id && !user.is_guest);

  useEffect(() => {
    if (!eligible || pathname === "/whats-new") return;
    api.get("/whats-new/unseen").then(({ data }) => setNote(data.note)).catch(() => {});
    // Check once per sign-in, not on every page change.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [eligible, user?.user_id]);

  const close = (goToPage) => {
    setNote(null);
    api.post("/whats-new/seen").catch(() => {});
    if (goToPage) navigate("/whats-new");
  };

  return (
    <Dialog open={Boolean(note)} onOpenChange={(o) => !o && close(false)}>
      <DialogContent data-testid="whats-new-popup" className="max-h-[85vh] max-w-lg overflow-y-auto border-2 border-border bg-background">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 font-fredoka text-xl">
            <Sparkles className="h-5 w-5 text-primary" /> What&apos;s New
          </DialogTitle>
          <DialogDescription className="font-nunito text-sm">Here&apos;s what changed since your last visit.</DialogDescription>
        </DialogHeader>
        {note && <NoteCard note={note} testid="whats-new-popup-note" />}
        <div className="flex flex-wrap justify-end gap-2">
          <button type="button" data-testid="whats-new-popup-all" onClick={() => close(true)} className="btn-ghost-cozy px-4 py-2 text-sm">
            See all updates
          </button>
          <button type="button" data-testid="whats-new-popup-ok" onClick={() => close(false)} className="btn-primary-cozy px-4 py-2 text-sm">
            Got it
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
