import { useState, useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Loader2, Crown, Heart } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function WelcomePage() {
  const { user, checkAuth } = useAuth();
  const [confirmed, setConfirmed] = useState(false);
  const tries = useRef(0);

  const isMember = user && (user.is_pro || user.is_supporter);

  useEffect(() => {
    // The subscription is granted by Paddle's webhook, which may land a moment
    // after redirect. Poll our own session a few times to reflect it.
    let timer;
    const poll = async () => {
      await checkAuth();
      tries.current += 1;
      if (tries.current < 8 && !confirmed) timer = setTimeout(poll, 2000);
    };
    poll();
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (isMember) setConfirmed(true);
  }, [isMember]);

  return (
    <div className="mx-auto flex max-w-lg flex-col items-center px-4 py-20 text-center" data-testid="welcome-page">
      {confirmed ? (
        <>
          <CheckCircle2 className="mb-4 h-16 w-16 text-primary" data-testid="welcome-confirmed" />
          <h1 className="font-fredoka text-3xl font-bold text-foreground sm:text-4xl">You're all set!</h1>
          <p className="mt-3 font-nunito text-base text-muted-foreground">
            Thank you for subscribing to{" "}
            <span className="inline-flex items-center gap-1 font-semibold text-foreground">
              {user.is_supporter ? <Heart className="h-4 w-4 text-primary" /> : <Crown className="h-4 w-4 text-primary" />}
              {user.is_supporter ? "Supporter" : "Pro"}
            </span>
            . Your perks are active.
          </p>
        </>
      ) : (
        <>
          <Loader2 className="mb-4 h-12 w-12 animate-spin text-primary" data-testid="welcome-pending" />
          <h1 className="font-fredoka text-2xl font-bold text-foreground">Confirming your subscription…</h1>
          <p className="mt-3 font-nunito text-sm text-muted-foreground">
            This usually takes a few seconds. Thanks for your patience!
          </p>
        </>
      )}
      <Link
        to="/home"
        data-testid="welcome-continue"
        className="mt-8 rounded-xl border-2 border-primary bg-primary px-6 py-3 font-fredoka text-sm font-bold text-primary-foreground transition-opacity hover:opacity-90"
      >
        Continue to PixelGarage
      </Link>
    </div>
  );
}
