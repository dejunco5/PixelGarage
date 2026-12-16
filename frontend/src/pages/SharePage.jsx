import { useEffect, useState } from "react";
import { SectionHeading } from "@/components/SectionHeading";
import { VehicleTitle } from "@/components/InfoBlocks";
import { useParams, Link } from "react-router-dom";
import { Loader2, Download, Warehouse, ScanLine, ArrowRight } from "lucide-react";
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
        <h1 className="font-fredoka text-page font-bold text-foreground">Artwork not found</h1>
        <p className="max-w-sm font-nunito text-body text-muted-foreground">
          This share link may have expired or been removed.
        </p>
        <Link to="/login?mode=register" data-testid="share-notfound-cta" className="btn-primary-cozy btn-md">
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
            <p className="font-data text-body text-muted-foreground">
              {data.owner_name ? `Collected by ${data.owner_name}` : "Collected on Art Garage"}
            </p>
            <h1
              data-testid="share-title"
              className="mt-1 font-fredoka text-page font-bold tracking-tight text-foreground"
            >
              <VehicleTitle make={data.make} model={data.model} />
            </h1>
            <div className="mt-3 flex flex-wrap gap-2 font-data text-body text-muted-foreground">
              {data.year && <span className="rounded-full border-2 border-border bg-card px-3 py-1">{data.year}</span>}
              {data.vehicle_type && <span className="rounded-full border-2 border-border bg-card px-3 py-1">{data.vehicle_type}</span>}
              {data.color && <span className="rounded-full border-2 border-border bg-card px-3 py-1">{data.color}</span>}
            </div>

            <button
              data-testid="share-download-btn"
              onClick={download}
              className="mt-5 flex items-center gap-2 font-fredoka text-body font-semibold text-muted-foreground transition-opacity hover:opacity-70"
            >
              <Download className="icon-md" /> Download this artwork
            </button>
            <p
              data-testid="share-fanart-note"
              className="mt-4 font-nunito text-detail leading-relaxed text-muted-foreground"
            >
              An original, transformative artwork — personal fan art, not official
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
              data-testid="share-signup-btn"
              className="btn-primary-cozy btn-md"
            >
              <ScanLine className="icon-md" /> Start scanning free
            </Link>
            <Link
              to="/login"
              data-testid="share-login-link"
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
