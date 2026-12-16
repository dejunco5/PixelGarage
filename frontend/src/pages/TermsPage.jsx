import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { LOGO_SRC } from "@/lib/appEnv";
import TermsContent from "@/components/legal/TermsContent";

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-background px-4 py-10" data-testid="terms-page">
      <div className="mx-auto max-w-3xl">
        <div className="mb-8 flex items-center justify-between">
          <Link to="/home" className="flex items-center gap-2" data-testid="terms-logo-link">
            <img
              src={LOGO_SRC}
              alt="Art Garage"
              data-testid="terms-logo-img"
              className="h-9 w-9 rounded-xl border-2 border-border object-cover"
            />
            <span className="font-fredoka text-section font-bold tracking-tight text-foreground">
              Art <span className="text-primary">Garage</span>
            </span>
          </Link>
          <Link
            to="/home"
            className="flex items-center gap-2 font-fredoka text-body font-medium text-primary hover:opacity-70"
            data-testid="terms-back-link"
          >
            <ArrowLeft className="icon-md" /> Back to app
          </Link>
        </div>

        <h1 className="font-fredoka text-page font-bold tracking-tight text-foreground">
          Terms of Service
        </h1>
        <p className="mt-2 font-nunito text-body text-muted-foreground">
          Last updated: December 5, 2026
        </p>

        <div className="mt-8">
          <TermsContent />
        </div>
      </div>
    </div>
  );
}
