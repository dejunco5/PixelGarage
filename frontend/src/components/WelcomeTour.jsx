import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";
import { PartyPopper, Camera, Trophy, Users, ArrowRight, ArrowLeft, KeyRound, Palette, ShieldCheck } from "lucide-react";
import TourKeyStep from "@/components/TourKeyStep";
import { LOOK_COUNT } from "@/components/StylePicker";
import { useAuth } from "@/context/AuthContext";
import api from "@/lib/api";
import { markScrollTop } from "@/lib/scrollIntent";
import { REPLAY_TOUR_EVENT } from "@/lib/tours";

const STEPS = [
  { Icon: PartyPopper, title: "Welcome to Art Garage", body: "Turn the rides you spot in the wild into crisp, collectible artworks. Here's the 20-second tour of how it works." },
  { Icon: Camera, title: "Capture any vehicle", body: "Take or upload a photo. AI identifies the make & model, saves the photo to your garage, and can turn it into a piece of artwork." },
  { key: "gemini", Icon: KeyRound, title: "Bring your own AI key", body: "Scans run on your own Google Gemini key. A free key identifies vehicles and saves photos; turning on billing in Google also unlocks artwork." },
  { Icon: Palette, title: "Make artwork & check rarity", body: `Turn any spot into artwork in ${LOOK_COUNT} looks, from pixel art to blueprints. AI also rates each vehicle's real-world rarity, from Common to Mythic. Tap the rarity pill to see why.` },
  { Icon: Trophy, title: "Collect & level up", body: "Grow your garage, earn badges, tackle daily quests, and climb the community leaderboards." },
  { Icon: Users, title: "Community, Map & Routes", body: "Share your spots, discover trending vibes, and explore located spots and driving routes on the world map." },
  { Icon: ShieldCheck, title: "You're in control", body: "Your spots appear in the Community feed and on the map. Choose an exact or approximate location (about 500 m) for each one, or set a default in Settings. Hidden photo data like GPS is removed, and new routes start private." },
];

export default function WelcomeTour() {
  const { user, setUser } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [replay, setReplay] = useState(false);
  const [i, setI] = useState(0);
  // Everyone without a key (Owner included) sees the key step.
  const needsKey = !!user && !user.has_gemini_key && user.scan_limit !== null;
  const [showKeyStep, setShowKeyStep] = useState(false);
  const steps = showKeyStep ? STEPS : STEPS.filter((s) => s.key !== "gemini");

  useEffect(() => {
    if (!open && user && !user.is_guest && user.onboarded === false) {
      setShowKeyStep(!user.has_gemini_key && user.scan_limit !== null);
      setOpen(true);
    }
  }, [user, open]);

  useEffect(() => {
    const onReplay = (e) => {
      if (!user || user.is_guest) return;
      const keyStep = !user.has_gemini_key && user.scan_limit !== null;
      const count = keyStep ? STEPS.length : STEPS.length - 1;
      setShowKeyStep(keyStep);
      setI(Math.min(e.detail?.step || 0, count - 1));
      setReplay(true);
      setOpen(true);
    };
    window.addEventListener(REPLAY_TOUR_EVENT, onReplay);
    return () => window.removeEventListener(REPLAY_TOUR_EVENT, onReplay);
  }, [user]);

  const finish = async ({ scan = false, guide = false } = {}) => {
    setOpen(false);
    if (!replay) {
      setUser((u) => (u ? { ...u, onboarded: true } : u));
      try {
        await api.post("/auth/onboarded");
      } catch {
        /* non-blocking */
      }
    }
    setReplay(false);
    if (guide) {
      markScrollTop();
      navigate("/guide/gemini-key", { state: { tourStep: i } });
    } else if (scan) {
      markScrollTop();
      navigate("/capture");
    }
  };

  if (!user || user.is_guest || (user.onboarded !== false && !replay)) return null;
  const step = steps[i];
  const { Icon } = step;
  const last = i === steps.length - 1;

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) finish(); }}>
      <DialogContent data-testid="welcome-tour" className="rounded-2xl border-2 border-border sm:max-w-md">
        <DialogHeader>
          <span className="mb-2 flex h-14 w-14 items-center justify-center rounded-2xl bg-muted text-foreground">
            <Icon className="icon-xl" />
          </span>
          <DialogTitle className="font-fredoka text-section">{step.title}</DialogTitle>
          <DialogDescription className="font-nunito text-body leading-relaxed">
            {step.body}
          </DialogDescription>
        </DialogHeader>

        {step.key === "gemini" && <TourKeyStep onOpenGuide={() => finish({ guide: true })} />}

        <div className="mt-2 flex items-center justify-center gap-1.5">
          {steps.map((s, idx) => (
            <span
              key={s.title}
              className={`h-1.5 rounded-full transition-all ${idx === i ? "w-5 bg-primary" : "w-1.5 bg-border"}`}
            />
          ))}
        </div>

        <div className="mt-4 flex items-center justify-between gap-3">
          <button
            data-testid="welcome-tour-skip"
            onClick={() => finish()}
            className="font-fredoka text-body font-semibold text-muted-foreground hover:text-foreground"
          >
            Skip
          </button>
          <div className="flex items-center gap-2">
            {i > 0 && (
              <button
                data-testid="welcome-tour-back"
                onClick={() => setI(i - 1)}
                className="btn-ghost-cozy btn-md"
              >
                <ArrowLeft className="icon-md" /> Back
              </button>
            )}
            <button
              data-testid="welcome-tour-next"
              onClick={() => (last ? (needsKey ? finish({ guide: true }) : finish({ scan: true })) : setI(i + 1))}
              className="btn-primary-cozy btn-md"
            >
              {last ? (needsKey ? "Get my free key" : "Capture your first ride") : "Next"} {!last && <ArrowRight className="icon-md" />}
            </button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
