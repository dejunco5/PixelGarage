import { useEffect, useState } from "react";
import { VehicleTitle } from "@/components/InfoBlocks";
import { useParams, Link } from "react-router-dom";
import { Loader2, Download, Sparkles, ScanLine, ArrowRight } from "lucide-react";
import api from "@/lib/api";
import { LOGO_SRC } from "@/lib/appEnv";

const ORIGIN = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/$/, "");

export default function SharePage() {
  const { shareId } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api
      .get(`/share/${shareId}`)
      .then(({ data }) => !cancelled && setData(data))
      .catch(() => !cancelled && setError(true));
    return () => {
      cancelled = true;
    };
  }, [shareId]);

  const download = () => {
    if (!data?.sprite_image) return;
    const a = document.createElement("a");
    a.href = data.sprite_image;
    a.download = `${data.make}_${data.model}_sprite.png`.replace(/\s+/g, "_");
    a.click();
  };

  if (error) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-background px-6 text-center">
        <img src={LOGO_SRC} alt="Art Garage" data-testid="share-notfound-logo" className="h-9 w-auto" />
        <h1 className="font-fredoka text-3xl font-bold text-foreground">Artwork not found</h1>
        <p className="max-w-sm font-nunito text-sm text-muted-foreground">
          This share link may have expired or been removed.
        </p>
        <Link to="/login?mode=register" data-testid="share-notfound-cta" className="btn-primary-cozy px-6 py-3">
          Explore Art Garage
        </Link>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  const name = [data.make, data.model].filter(Boolean).join(" ");

  return (
    <div className="min-h-screen bg-background px-5 py-10 sm:py-16" data-testid="share-page">
      <div className="mx-auto max-w-2xl">
        {/* Brand */}
        <div className="mb-8 flex items-center justify-center gap-2">
          <img src={LOGO_SRC} alt="Art Garage" className="h-8 w-auto" />
        </div>

        {/* Snap */}
        <img
          src={`${ORIGIN}/api/s/${shareId}/polaroid.png`}
          alt={`${name} artwork`}
          data-testid="share-sprite"
          className="mx-auto block w-auto max-w-full max-h-[78vh] object-contain drop-shadow-xl"
        />

        <div className="card-cozy mt-8 p-6">
            <p className="font-vt323 text-[14px] uppercase tracking-widest text-secondary">
              {data.owner_name ? `Collected by ${data.owner_name}` : "Collected on Art Garage"}
            </p>
            <h1
              data-testid="share-title"
              className="mt-1 font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl"
            >
              <VehicleTitle make={data.make} model={data.model} />
            </h1>
            <div className="mt-3 flex flex-wrap gap-2 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
              {data.year && <span className="rounded-full border-2 border-border bg-card px-3 py-1">{data.year}</span>}
              {data.vehicle_type && <span className="rounded-full border-2 border-border bg-card px-3 py-1">{data.vehicle_type}</span>}
              {data.color && <span className="rounded-full border-2 border-border bg-card px-3 py-1">{data.color}</span>}
            </div>

            <button
              data-testid="share-download-btn"
              onClick={download}
              className="mt-5 flex items-center gap-2 font-fredoka text-sm font-semibold text-secondary transition-opacity hover:opacity-70"
            >
              <Download className="h-4 w-4" /> Download this artwork
            </button>
            <p
              data-testid="share-fanart-note"
              className="mt-4 font-nunito text-xs leading-relaxed text-muted-foreground"
            >
              An original, transformative artwork — personal fan art, not official
              merchandise, and not affiliated with, endorsed by, or sponsored by any vehicle
              manufacturer or brand.
            </p>
        </div>

        {/* Conversion CTA */}
        <div className="mt-8 rounded-2xl border-2 border-b-4 border-primary bg-primary/10 p-6 text-center">
          <span className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/20 text-primary">
            <Sparkles className="h-6 w-6" />
          </span>
          <h2 className="font-fredoka text-2xl font-bold text-foreground">Build your own garage</h2>
          <p className="mx-auto mt-2 max-w-md font-nunito text-sm text-muted-foreground">
            Spot any car, bike, boat or plane and watch AI render it into a clean piece of artwork.
            Collect them all, earn badges, and map your finds.
          </p>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
            <Link
              to="/login?mode=register"
              data-testid="share-signup-btn"
              className="btn-primary-cozy flex items-center gap-2 px-6 py-3"
            >
              <ScanLine className="h-4 w-4" /> Start scanning free
            </Link>
            <Link
              to="/login"
              data-testid="share-login-link"
              className="btn-ghost-cozy flex items-center gap-2 px-6 py-3"
            >
              Sign in <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
