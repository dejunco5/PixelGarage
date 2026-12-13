import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";
import { ScanLine, Users, Map as MapIcon, Sparkles, ArrowRight, ArrowLeft } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { markScrollTop } from "@/lib/scrollIntent";
import { REPLAY_TOUR_EVENT } from "@/lib/tours";

const STEPS = [
  { Icon: Sparkles, title: "Welcome to Art Garage", body: "You're exploring a live, read-only demo. Here's the 20-second tour of the core loop — sign up anytime to build your own garage." },
  { Icon: ScanLine, title: "Scan any vehicle", body: "Take or upload a photo and watch it turn into a crisp piece of artwork. Try the Demo Scan — no AI is used here." },
  { Icon: Users, title: "Community", body: "See what other spotters are catching, this week's trending vibes, and global leaderboards." },
  { Icon: MapIcon, title: "Map & Routes", body: "Explore located spots on the world map, and driving routes with weather and animated traces." },
];

export default function DemoTour() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [i, setI] = useState(0);

  useEffect(() => {
    if (user?.is_guest && !localStorage.getItem("pg-demo-tour-seen")) {
      setOpen(true);
    }
  }, [user]);

  useEffect(() => {
    const onReplay = () => {
      if (!user?.is_guest) return;
      setI(0);
      setOpen(true);
    };
    window.addEventListener(REPLAY_TOUR_EVENT, onReplay);
    return () => window.removeEventListener(REPLAY_TOUR_EVENT, onReplay);
  }, [user]);

  const finish = ({ scan = false } = {}) => {
    localStorage.setItem("pg-demo-tour-seen", "1");
    setOpen(false);
    if (scan) {
      markScrollTop();
      navigate("/capture");
    }
  };

  if (!user?.is_guest) return null;
  const step = STEPS[i];
  const { Icon } = step;
  const last = i === STEPS.length - 1;

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) finish(); }}>
      <DialogContent data-testid="demo-tour" className="rounded-2xl border-2 border-border sm:max-w-md">
        <DialogHeader>
          <span className="mb-2 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            <Icon className="h-7 w-7" />
          </span>
          <DialogTitle className="font-fredoka text-2xl">{step.title}</DialogTitle>
          <DialogDescription className="font-nunito text-sm leading-relaxed">
            {step.body}
          </DialogDescription>
        </DialogHeader>

        <div className="mt-2 flex items-center justify-center gap-1.5">
          {STEPS.map((s, idx) => (
            <span
              key={s.title}
              className={`h-1.5 rounded-full transition-all ${idx === i ? "w-5 bg-primary" : "w-1.5 bg-border"}`}
            />
          ))}
        </div>

        <div className="mt-4 flex items-center justify-between gap-3">
          <button
            data-testid="demo-tour-skip"
            onClick={() => finish()}
            className="font-fredoka text-sm font-semibold text-muted-foreground hover:text-foreground"
          >
            Skip
          </button>
          <div className="flex items-center gap-2">
            {i > 0 && (
              <button
                data-testid="demo-tour-back"
                onClick={() => setI(i - 1)}
                className="btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm"
              >
                <ArrowLeft className="h-4 w-4" /> Back
              </button>
            )}
            <button
              data-testid="demo-tour-next"
              onClick={() => (last ? finish({ scan: true }) : setI(i + 1))}
              className="btn-primary-cozy flex items-center gap-1.5 px-5 py-2 text-sm"
            >
              {last ? "Try the demo scan" : "Next"} {!last && <ArrowRight className="h-4 w-4" />}
            </button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
