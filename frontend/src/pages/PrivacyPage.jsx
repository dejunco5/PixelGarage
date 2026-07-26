import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { LOGO_SRC } from "@/lib/appEnv";

const CONTACT_EMAIL = "info@pixelgarage.net";

function Section({ id, title, children }) {
  return (
    <section id={id} data-testid={`privacy-section-${id}`}>
      <h2 className="mb-2 font-fredoka text-xl font-semibold text-foreground">{title}</h2>
      <div className="flex flex-col gap-3 text-foreground/90">{children}</div>
    </section>
  );
}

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
          Last updated: July 25, 2026
        </p>

        <div className="mt-8 flex flex-col gap-7 font-nunito text-sm leading-relaxed">
          <p className="text-muted-foreground">
            This Privacy Policy explains what information PixelGarage, LLC ("PixelGarage",
            "we", "us") collects, how we use it, who we share it with, and the choices
            you have. By creating an account or using PixelGarage you agree to the
            practices described here. If you don't agree, please don't use the app.
          </p>

          <Section id="collect" title="Information we collect">
            <p>
              <strong>Account information.</strong> When you register we store your
              display name, email address, and a securely hashed password. If you sign
              in with Google, we receive your basic Google profile (name, email,
              profile picture) instead of a password. We require email verification
              before your account is active.
            </p>
            <p>
              <strong>Vehicle scans.</strong> For each scan we store the photo you
              submit, the pixel-art sprite we generate from it, and the recognized
              vehicle details (make, model, type, etc.). We automatically detect and
              blur visible license plates before storing the photo.
            </p>
            <p>
              <strong>Location.</strong> Only if you choose to tag a scan or record a
              route do we store location data. You control the precision: an
              <em> exact</em> point, or an <em>approximate</em> point that we
              deliberately fuzz by roughly half a kilometre. Your "home area" is
              hidden from your public profile by default.
            </p>
            <p>
              <strong>Content you create.</strong> Routes (GPS paths and distance),
              events, garage notes, profile details (bio, dream car), follows, and
              reactions. Some of this appears publicly if you choose to share it (see
              "Sharing & visibility").
            </p>
            <p>
              <strong>Technical &amp; security data.</strong> We keep sign-in session
              records, and we set a private "remembered device" identifier so we can
              alert you by email about sign-ins from a new device. That alert email may
              include the approximate city/country derived from the sign-in IP address.
              We also process your IP address for security, rate-limiting, and abuse
              prevention.
            </p>
            <p>
              <strong>Payments.</strong> If you upgrade to Pro, our Merchant of Record
              (Paddle) acts as reseller and handles your card details and any applicable
              sales tax/VAT. We never see or store your full card number — we only record
              that a payment succeeded and your Pro status.
            </p>
          </Section>

          <Section id="use" title="How we use your information">
            <ul className="list-disc space-y-1 pl-5">
              <li>To provide the core app: recognizing vehicles, generating sprites, and running your garage, badges, routes, map, and community features.</li>
              <li>To authenticate you, keep you signed in, and protect your account (device alerts, brute-force and abuse protection).</li>
              <li>To send you transactional email: verification, password reset, welcome, security alerts, and — only if you opt in — activity digests.</li>
              <li>To process Pro payments and manage your membership.</li>
              <li>To display advertising to non-Pro users and to keep the service running and improving.</li>
              <li>To moderate uploaded photos and text for safety.</li>
            </ul>
          </Section>

          <Section id="sharing" title="Sharing &amp; visibility">
            <p>
              You control what's public. Your profile can be set to <strong>Public</strong>{" "}
              or <strong>Private</strong> in Settings, and your home area is hidden
              publicly by default. Collected scans may appear in the community feed,
              map, spotlight, and leaderboards. Anyone with a share link you create can
              view that shared item. We do not sell your personal information.
            </p>
          </Section>

          <Section id="processors" title="Service providers we use">
            <p>
              We rely on trusted third parties ("sub-processors") to run the app. They
              process data only to provide their service to us:
            </p>
            <ul className="list-disc space-y-1 pl-5">
              <li><strong>Google Gemini API</strong> — receives your scan photo to identify the vehicle and generate its sprite and descriptions.</li>
              <li><strong>OpenAI Moderation</strong> — checks uploaded photos and text for unsafe content.</li>
              <li><strong>Paddle</strong> — our Merchant of Record; processes Pro/Supporter payments and handles all card data and sales tax/VAT.</li>
              <li><strong>Resend</strong> — delivers our transactional and digest emails.</li>
              <li><strong>Google AdSense</strong> — serves ads to non-Pro users (see "Advertising &amp; cookies").</li>
              <li><strong>Object storage &amp; database providers</strong> — host your images and store your account data.</li>
              <li><strong>ipwho.is</strong> — provides an approximate location from an IP address, used only for new-device sign-in alert emails.</li>
            </ul>
          </Section>

          <Section id="cookies" title="Advertising &amp; cookies">
            <p>
              We use strictly necessary cookies to keep you signed in and to protect
              against cross-site request forgery, plus a "remembered device" cookie for
              security alerts. We do not use third-party analytics trackers.
            </p>
            <p>
              For non-Pro users we display ads via <strong>Google AdSense</strong>,
              which may use cookies to serve and measure ads, including personalized
              ads. You can control or opt out of personalized advertising at{" "}
              <a href="https://www.google.com/settings/ads" target="_blank" rel="noreferrer" className="font-semibold text-primary underline">Google Ad Settings</a>{" "}
              and{" "}
              <a href="https://www.aboutads.info/choices/" target="_blank" rel="noreferrer" className="font-semibold text-primary underline">aboutads.info</a>.
              PixelGarage Pro members see no ads.
            </p>
          </Section>

          <Section id="retention" title="Data retention">
            <p>
              We keep your account and content until you delete them or ask us to
              delete your account. Guest/anonymous sessions and their temporary data are
              automatically removed within about a day. Note that images sent to our
              object store may persist there even after a record is removed from the app.
            </p>
          </Section>

          <Section id="rights" title="Your rights &amp; choices">
            <p>You can, at any time:</p>
            <ul className="list-disc space-y-1 pl-5">
              <li>Delete individual scans from your garage.</li>
              <li>Set your profile to public or private and control location precision and home-area visibility.</li>
              <li>Turn email digests off, or unsubscribe using the link in any digest email.</li>
              <li>Change your password and sign out of all devices.</li>
              <li>Request access to, correction of, or deletion of your personal data, or a copy of it, by contacting us.</li>
            </ul>
            <p>
              Depending on where you live, you may have additional rights under laws
              such as the <strong>GDPR</strong> (access, rectification, erasure,
              portability, restriction, and objection) or the <strong>CCPA/CPRA</strong>{" "}
              (to know, delete, and opt out of the "sale"/"sharing" of personal
              information). We do not sell personal information; the only "sharing" is
              cookie-based advertising, which you can opt out of via the links above.
              To exercise any right, email us at{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>.
            </p>
          </Section>

          <Section id="security" title="Security">
            <p>
              We protect your data with measures including hashed passwords, hashed
              session tokens, encryption in transit (HTTPS), CSRF protection,
              rate-limiting, and new-device sign-in alerts. No method of storage or
              transmission is 100% secure, but we work to protect your information and
              to respond promptly to issues.
            </p>
          </Section>

          <Section id="children" title="Children">
            <p>
              PixelGarage is not directed to children under 13 (or the minimum age
              required in your country), and we do not knowingly collect their personal
              information. If you believe a child has provided us data, contact us and
              we'll remove it.
            </p>
          </Section>

          <Section id="international" title="International users">
            <p>
              We and our service providers may process and store your information in
              countries other than your own, including the United States. By using
              PixelGarage you consent to this transfer, subject to the protections
              described in this policy.
            </p>
          </Section>

          <Section id="changes" title="Changes to this policy">
            <p>
              We may update this policy as the app evolves. We'll revise the "Last
              updated" date above and, for significant changes, provide a more prominent
              notice. Your continued use of PixelGarage after an update means you accept
              the revised policy.
            </p>
          </Section>

          <Section id="contact" title="Contact us">
            <p>
              Questions about this policy or your data? Email us at{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>.
            </p>
          </Section>
        </div>
      </div>
    </div>
  );
}
