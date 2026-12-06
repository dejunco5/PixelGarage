import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { LOGO_SRC } from "@/lib/appEnv";
import PrivacyContent from "@/components/legal/PrivacyContent";

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-background px-4 py-10" data-testid="privacy-page">
      <div className="mx-auto max-w-3xl">
        <div className="mb-8 flex items-center justify-between">
          <Link to="/home" className="flex items-center gap-2" data-testid="privacy-logo-link">
            <img
              src={LOGO_SRC}
              alt="PixelGarage"
              data-testid="privacy-logo-img"
              className="h-9 w-9 rounded-xl border-2 border-border object-cover"
            />
            <span className="font-fredoka text-lg font-bold tracking-tight text-foreground">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </Link>
          <Link
            to="/home"
            className="flex items-center gap-2 font-fredoka text-sm font-medium text-primary hover:opacity-70"
            data-testid="privacy-back-link"
          >
            <ArrowLeft className="h-4 w-4" /> Back to app
          </Link>
        </div>

        <h1 className="font-fredoka text-4xl font-bold tracking-tight text-foreground">
          Privacy Policy
        </h1>
        <p className="mt-2 font-nunito text-sm text-muted-foreground">
          Last updated: December 5, 2026
        </p>

        <div className="mt-8">
          <PrivacyContent />
        </div>
      </div>
    </div>
  );
}
