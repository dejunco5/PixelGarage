import { Link } from "react-router-dom";
import { Gauge, ArrowLeft } from "lucide-react";

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-background px-4 py-10">
      <div className="mx-auto max-w-3xl">
        <div className="mb-8 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-primary-foreground">
              <Gauge className="h-5 w-5" />
            </span>
            <span className="font-fredoka text-lg font-bold tracking-tight text-foreground">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </div>
          <Link
            to="/scan"
            className="flex items-center gap-2 font-fredoka text-sm font-medium text-primary hover:opacity-70"
          >
            <ArrowLeft className="h-4 w-4" /> Back to app
          </Link>
        </div>

        <h1 className="font-fredoka text-4xl font-bold tracking-tight text-foreground">
          Privacy Policy
        </h1>
        <p className="mt-2 font-nunito text-sm text-muted-foreground">
          Last updated: July 2026
        </p>

        <div className="mt-8 flex flex-col gap-6 font-nunito text-sm leading-relaxed text-foreground">
          <section>
            <h2 className="mb-2 font-fredoka text-xl font-semibold">What we collect</h2>
            <p>
              When you create an account we store your name, email, and an
              encrypted password (or Google profile if you sign in with Google).
              For each vehicle you scan we store the photo you upload, the
              generated sprite, the recognized details, and — only if you choose
              to tag it — an approximate or exact location.
            </p>
          </section>
          <section>
            <h2 className="mb-2 font-fredoka text-xl font-semibold">How we use it</h2>
            <p>
              Your scans power your personal garage, badges, and the public feed
              and map. Images are sent to Google's Gemini API to identify the
              vehicle and generate its pixel sprite.
            </p>
          </section>
          <section>
            <h2 className="mb-2 font-fredoka text-xl font-semibold">Advertising &amp; cookies</h2>
            <p>
              We use cookies to keep you signed in. We also display ads via Google
              AdSense, which may use cookies to serve relevant ads and measure
              performance. You can opt out of personalized advertising via{" "}
              <a
                href="https://www.google.com/settings/ads"
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-primary underline"
              >
                Google Ad Settings
              </a>
              . PixelGarage Pro members see no ads.
            </p>
          </section>
          <section>
            <h2 className="mb-2 font-fredoka text-xl font-semibold">Payments</h2>
            <p>
              Pro upgrades are processed by Stripe. We never see or store your
              card details; Stripe handles all payment information securely.
            </p>
          </section>
          <section>
            <h2 className="mb-2 font-fredoka text-xl font-semibold">Your choices</h2>
            <p>
              You can delete any scan from your garage at any time. To delete your
              account or request your data, contact us. This policy may be updated
              as the app evolves.
            </p>
          </section>
        </div>
      </div>
    </div>
  );
}
