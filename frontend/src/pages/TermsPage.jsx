import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { LOGO_SRC } from "@/lib/appEnv";

const CONTACT_EMAIL = "info@pixelgarage.net";

function Section({ id, title, children }) {
  return (
    <section id={id} data-testid={`terms-section-${id}`}>
      <h2 className="mb-2 font-fredoka text-xl font-semibold text-foreground">{title}</h2>
      <div className="flex flex-col gap-3 text-foreground/90">{children}</div>
    </section>
  );
}

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-background px-4 py-10" data-testid="terms-page">
      <div className="mx-auto max-w-3xl">
        <div className="mb-8 flex items-center justify-between">
          <Link to="/home" className="flex items-center gap-2" data-testid="terms-logo-link">
            <img
              src={LOGO_SRC}
              alt="PixelGarage"
              data-testid="terms-logo-img"
              className="h-9 w-9 rounded-xl border-2 border-border object-cover"
            />
            <span className="font-fredoka text-lg font-bold tracking-tight text-foreground">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </Link>
          <Link
            to="/home"
            className="flex items-center gap-2 font-fredoka text-sm font-medium text-primary hover:opacity-70"
            data-testid="terms-back-link"
          >
            <ArrowLeft className="h-4 w-4" /> Back to app
          </Link>
        </div>

        <h1 className="font-fredoka text-4xl font-bold tracking-tight text-foreground">
          Terms of Service
        </h1>
        <p className="mt-2 font-nunito text-sm text-muted-foreground">
          Last updated: July 25, 2026
        </p>

        <div className="mt-8 flex flex-col gap-7 font-nunito text-sm leading-relaxed">
          <p className="text-muted-foreground">
            These Terms of Service ("Terms") are a legal agreement between you and
            PixelGarage, LLC ("PixelGarage", "we", "us") governing your use of the
            PixelGarage app and website (the "Service"). By creating an account or
            using the Service you agree to these Terms and to our{" "}
            <Link to="/privacy" className="font-semibold text-primary underline">Privacy Policy</Link>.
            If you don't agree, please don't use the Service.
          </p>

          <Section id="eligibility" title="1. Eligibility">
            <p>
              You must be at least 13 years old (or the minimum age of digital consent
              in your country) to use PixelGarage. By using the Service you represent
              that you meet this requirement and that the information you provide is
              accurate.
            </p>
          </Section>

          <Section id="accounts" title="2. Your account">
            <p>
              You're responsible for your account and for keeping your password
              secure. Don't share your account or let others use it. Notify us promptly
              at{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>{" "}
              if you suspect unauthorized access. You may delete your account at any time.
            </p>
          </Section>

          <Section id="acceptable-use" title="3. Acceptable use">
            <p>You agree not to:</p>
            <ul className="list-disc space-y-1 pl-5">
              <li>Upload content that is illegal, infringing, hateful, harassing, sexually explicit, or otherwise objectionable.</li>
              <li>Photograph or upload images in a way that harasses people or invades their privacy, or upload other people's private or identifying information.</li>
              <li>Use the Service to stalk, track, or endanger any person.</li>
              <li>Attempt to defeat, bypass, or abuse license-plate blurring, moderation, rate limits, or security features.</li>
              <li>Scrape, crawl, reverse-engineer, or bulk-download the Service, or abuse the AI/recognition features (e.g., to process content unrelated to vehicles).</li>
              <li>Interfere with, overload, or disrupt the Service or attempt unauthorized access to it or other users' data.</li>
            </ul>
            <p>We may remove content and suspend or terminate accounts that violate these rules.</p>
          </Section>

          <Section id="content" title="4. Your content &amp; license">
            <p>
              You keep ownership of the photos, notes, routes, and other content you
              submit ("Your Content"). You grant PixelGarage, LLC a non-exclusive, worldwide,
              royalty-free license to host, store, process, adapt (including generating
              pixel-art sprites and descriptions), and display Your Content as needed to
              operate and provide the Service — including showing content you choose to
              make public in the community feed, map, spotlight, and leaderboards.
            </p>
            <p>
              You are responsible for Your Content and represent that you have the
              rights to submit it and that it doesn't violate these Terms or the rights
              of others.
            </p>
          </Section>

          <Section id="ip" title="5. Sprites, recognition &amp; intellectual property">
            <p>
              PixelGarage generates original, transformative pixel-art fan art for your
              personal collection. Sprites are <strong>not</strong> official merchandise
              and are <strong>not</strong> affiliated with, endorsed by, or sponsored by
              any vehicle manufacturer or brand. Vehicle names and logos belong to their
              respective owners.
            </p>
            <p>
              Vehicle recognition, sprites, and descriptions are produced by automated AI
              and may be inaccurate or incomplete. They are provided for entertainment
              and personal use, "as is," and should not be relied upon as authoritative.
            </p>
            <p>
              The Service itself — including its software, design, and branding (other
              than Your Content) — is owned by PixelGarage, LLC and protected by law.
            </p>
          </Section>

          <Section id="payments" title="6. Pro, Supporter &amp; payments">
            <p>
              PixelGarage is free to use. You may optionally subscribe to a{" "}
              <strong>Pro</strong> plan (which removes ads) or a <strong>Supporter</strong>{" "}
              plan (Pro perks plus a Supporter badge). Plans are available on a{" "}
              <strong>monthly or yearly</strong> basis and are{" "}
              <strong>recurring subscriptions that automatically renew</strong> at the
              end of each billing period until you cancel.
            </p>
            <p>
              Payments are processed by <strong>Paddle</strong>, our Merchant of Record,
              who acts as the reseller and handles billing, renewals and any applicable
              sales tax/VAT; we don't store your card details. The price and billing
              period are shown at checkout before you confirm; prices may change over
              time, and we'll give notice of changes to a recurring price where required.
            </p>
            <p>
              <strong>Cancelling.</strong> You can cancel anytime from{" "}
              <Link to="/settings" className="font-semibold text-primary underline">Settings → Membership</Link>,
              which opens your secure Paddle billing portal. When you cancel, your plan
              stops renewing and you keep your benefits until the end of the period you've
              already paid for.
            </p>
            <p>
              <strong>Refunds.</strong> We offer a{" "}
              <strong>30-day money-back guarantee</strong> on subscription payments — see
              our{" "}
              <Link to="/refund" className="font-semibold text-primary underline">Refund &amp; Cancellation Policy</Link>{" "}
              for full details. If you believe you were charged in error, contact us at{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>.
            </p>
          </Section>

          <Section id="ads" title="7. Advertising">
            <p>
              We display ads to non-Pro users via Google AdSense. See our{" "}
              <Link to="/privacy" className="font-semibold text-primary underline">Privacy Policy</Link>{" "}
              for how advertising cookies work and how to opt out of personalized ads.
            </p>
          </Section>

          <Section id="privacy" title="8. Privacy">
            <p>
              Your use of the Service is also governed by our{" "}
              <Link to="/privacy" className="font-semibold text-primary underline">Privacy Policy</Link>,
              which explains what we collect and your choices around location, profile
              visibility, and communications.
            </p>
          </Section>

          <Section id="thirdparty" title="9. Third-party services">
            <p>
              The Service integrates third-party providers (including Google, OpenAI,
              Paddle, Resend, and mapping/storage providers). We're not responsible for
              third-party services, and your use of them may be subject to their own
              terms.
            </p>
          </Section>

          <Section id="termination" title="10. Suspension &amp; termination">
            <p>
              You may stop using the Service and delete your account at any time. We may
              suspend or terminate your access if you violate these Terms, if required
              for security or legal reasons, or if we discontinue the Service. Sections
              that by their nature should survive termination (e.g., content license for
              already-public content, disclaimers, limitation of liability, governing
              law) will survive.
            </p>
          </Section>

          <Section id="disclaimer" title="11. Disclaimers">
            <p>
              THE SERVICE IS PROVIDED "AS IS" AND "AS AVAILABLE," WITHOUT WARRANTIES OF
              ANY KIND, EXPRESS OR IMPLIED, INCLUDING MERCHANTABILITY, FITNESS FOR A
              PARTICULAR PURPOSE, AND NON-INFRINGEMENT. We don't warrant that the Service
              will be uninterrupted, error-free, or that AI-generated results will be
              accurate.
            </p>
          </Section>

          <Section id="liability" title="12. Limitation of liability">
            <p>
              To the maximum extent permitted by law, PixelGarage, LLC will not be liable for
              any indirect, incidental, special, consequential, or punitive damages, or
              loss of data, arising from your use of the Service. Our total liability for
              any claim relating to the Service will not exceed the greater of the amount
              you paid us in the 12 months before the claim or US $50.
            </p>
          </Section>

          <Section id="indemnity" title="13. Indemnification">
            <p>
              You agree to indemnify and hold PixelGarage, LLC harmless from claims, damages,
              and expenses arising out of Your Content or your violation of these Terms
              or of any law or the rights of a third party.
            </p>
          </Section>

          <Section id="law" title="14. Governing law">
            <p>
              These Terms are governed by the laws of the <strong>Commonwealth of
              Pennsylvania, USA</strong>, without regard to its conflict-of-laws rules.
              You agree that any dispute relating to these Terms or the Service will be
              brought exclusively in the state or federal courts located in Pennsylvania,
              and you consent to their jurisdiction — except where applicable law grants
              you the right to bring a claim in your local courts.
            </p>
          </Section>

          <Section id="changes" title="15. Changes to these Terms">
            <p>
              We may update these Terms as the Service evolves. We'll revise the "Last
              updated" date above and, for material changes, provide a more prominent
              notice. Your continued use of the Service after an update means you accept
              the revised Terms.
            </p>
          </Section>

          <Section id="contact" title="16. Contact us">
            <p>
              Questions about these Terms? Email us at{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>.
            </p>
          </Section>
        </div>
      </div>
    </div>
  );
}
