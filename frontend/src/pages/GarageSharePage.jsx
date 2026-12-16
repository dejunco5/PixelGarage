import { useEffect, useState } from "react";
import { SectionHeading } from "@/components/SectionHeading";
import { VehicleTitle } from "@/components/InfoBlocks";
import { useParams, Link } from "react-router-dom";
import { Loader2, Sparkles, Warehouse, ScanLine, ArrowRight, Trophy, Car } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { LOGO_SRC } from "@/lib/appEnv";

export default function GarageSharePage() {
  const { shareId } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api
      .get(`/garage-share/${shareId}`)
      .then(({ data }) => !cancelled && setData(data))
      .catch(() => !cancelled && setError(true));
    return () => {
      cancelled = true;
    };
  }, [shareId]);

  if (error) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-background px-6 text-center">
        <img src={LOGO_SRC} alt="Art Garage" data-testid="garage-share-notfound-logo" className="h-9 w-auto" />
        <h1 className="font-fredoka text-page font-bold text-foreground">Garage not found</h1>
        <p className="max-w-sm font-nunito text-body text-muted-foreground">
          This share link may have expired or been removed.
        </p>
        <Link to="/login?mode=register" data-testid="garage-share-notfound-cta" className="btn-primary-cozy btn-md">
          Explore Art Garage
        </Link>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="icon-art animate-spin text-muted-foreground" />
      </div>
    );
  }

  const sprites = data.sprites || [];

  return (
    <div className="min-h-screen bg-background px-5 py-10 sm:py-16" data-testid="garage-share-page">
      <div className="mx-auto max-w-3xl">
        {/* Brand */}
        <div className="mb-8 flex items-center justify-center gap-2">
          <img src={LOGO_SRC} alt="Art Garage" className="h-8 w-auto" />
        </div>

        {/* Collage card */}
        <div className="card-cozy overflow-hidden p-0">
          <div className="flex flex-col items-center gap-3 border-b-2 border-border/60 p-6 text-center">
            {data.owner_picture ? (
              <img
                src={mediaUrl(data.owner_picture)}
                alt={data.owner_name || "Driver"}
                className="h-14 w-14 rounded-full border-2 border-border object-cover"
              />
            ) : (
              <span className="flex h-14 w-14 items-center justify-center rounded-full border-2 border-border bg-muted text-foreground">
                <Car className="icon-md" />
              </span>
            )}
            <h1
              data-testid="garage-share-title"
              className="font-fredoka text-page font-bold tracking-tight text-foreground"
            >
              {data.owner_name ? `${data.owner_name}'s ` : ""}
              <span className="text-foreground">garage</span>
            </h1>
            <div className="flex flex-wrap justify-center gap-2 font-data text-body text-muted-foreground">
              <span className="flex items-center gap-1 rounded-full border-2 border-border bg-card px-3 py-1">
                <Sparkles className="icon-sm" /> {data.total_sprites} {data.total_sprites === 1 ? "artwork" : "artworks"}
              </span>
              <span className="flex items-center gap-1 rounded-full border-2 border-border bg-card px-3 py-1">
                <Trophy className="icon-sm" /> {data.badges} badges
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 p-5 sm:grid-cols-3">
            {sprites.map((s) => (
              <div
                key={s.id}
                data-testid={`garage-share-sprite-${s.id}`}
                className="rounded-2xl border-2 border-border bg-muted p-3"
              >
                <div className="flex aspect-square items-center justify-center overflow-hidden">
                  <img
                    src={mediaUrl(s.sprite_image)}
                    alt={`${s.make} ${s.model} artwork`}
                    className="h-full w-full object-contain"
                  />
                </div>
                <p className="mt-2 truncate text-center font-fredoka text-body font-semibold text-foreground">
                  <VehicleTitle make={s.make} model={s.model} />
                </p>
              </div>
            ))}
          </div>

          <p className="px-6 pb-6 font-nunito text-detail leading-relaxed text-muted-foreground">
            Original, transformative artworks — personal fan art, not official
            merchandise, and not affiliated with, endorsed by, or sponsored by any vehicle
            manufacturer or brand.
          </p>
        </div>

        {/* Conversion CTA */}
        <div className="mt-8 rounded-2xl border-2 border-b-4 border-border bg-muted p-6 text-center">
          <span className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-muted text-foreground">
            <Warehouse className="icon-md" />
          </span>
          <SectionHeading as="h2" kicker="share-cta">Build your own garage</SectionHeading>
          <p className="mx-auto mt-2 max-w-md font-nunito text-body text-muted-foreground">
            Spot any car, bike, boat or plane and watch AI render it into a clean piece of artwork.
            Collect them all, earn badges, and map your finds.
          </p>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
            <Link
              to="/login?mode=register"
              data-testid="garage-share-signup-btn"
              className="btn-primary-cozy btn-md"
            >
              <ScanLine className="icon-md" /> Start scanning free
            </Link>
            <Link
              to="/login"
              data-testid="garage-share-login-link"
              className="btn-ghost-cozy btn-md"
            >
              Sign in <ArrowRight className="icon-md" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
