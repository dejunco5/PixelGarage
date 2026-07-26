import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Home, Compass } from "lucide-react";
import api from "@/lib/api";
import { LOGO_SRC } from "@/lib/appEnv";

export default function NotFoundPage() {
  const [sprite, setSprite] = useState(null);

  // Grab a random public sprite so even a dead end feels on-brand and fun.
  useEffect(() => {
    let cancelled = false;
    api
      .get("/feed?limit=40&sort=newest")
      .then(({ data }) => {
        if (cancelled) return;
        const withSprite = (Array.isArray(data) ? data : []).filter((d) => d?.sprite_image);
        if (withSprite.length) {
          setSprite(withSprite[Math.floor(Math.random() * withSprite.length)]);
        }
      })
      .catch(() => { /* no sprite — the page still stands on its own */ });
    return () => { cancelled = true; };
  }, []);

  return (
    <div
      data-testid="notfound-page"
      className="flex min-h-screen flex-col items-center justify-center gap-5 bg-background px-6 py-16 text-center"
    >
      <Link to="/home" data-testid="notfound-logo-link" className="flex items-center gap-2">
        <img
          src={LOGO_SRC}
          alt="PixelGarage"
          data-testid="notfound-logo-img"
          className="h-10 w-10 rounded-xl border-2 border-border object-cover"
        />
        <span className="font-fredoka text-lg font-bold tracking-tight text-foreground">
          Pixel<span className="text-primary">Garage</span>
        </span>
      </Link>

      {sprite && (
        <div data-testid="notfound-sprite" className="flex flex-col items-center gap-1.5">
          <div className="rounded-2xl border-2 border-b-4 border-border bg-card p-3 shadow-sm">
            <img
              src={sprite.sprite_image}
              alt={`${sprite.make || ""} ${sprite.model || ""} pixel sprite`}
              data-testid="notfound-sprite-img"
              style={{ imageRendering: "pixelated" }}
              className="h-28 w-40 object-contain sm:h-32 sm:w-48"
            />
          </div>
          <p className="font-vt323 text-sm uppercase tracking-widest text-muted-foreground">
            You found a wild{" "}
            <span className="text-foreground">
              {[sprite.make, sprite.model].filter(Boolean).join(" ") || "sprite"}
            </span>{" "}
            instead
          </p>
        </div>
      )}

      <p className="font-vt323 text-6xl leading-none tracking-widest text-primary sm:text-7xl">404</p>

      <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
        This road leads nowhere
      </h1>
      <p className="max-w-sm font-nunito text-base text-muted-foreground">
        The page you're looking for took a wrong turn or doesn't exist anymore. Let's get you back
        to the garage.
      </p>

      <div className="mt-2 flex flex-wrap items-center justify-center gap-3">
        <Link
          to="/home"
          data-testid="notfound-home-btn"
          className="btn-primary-cozy flex items-center gap-2 px-6 py-3"
        >
          <Home className="h-4 w-4" /> Back home
        </Link>
        <Link
          to="/feed"
          data-testid="notfound-explore-btn"
          className="btn-ghost-cozy flex items-center gap-2 px-6 py-3"
        >
          <Compass className="h-4 w-4" /> Explore the community
        </Link>
      </div>
    </div>
  );
}
