import { SectionHeading } from "@/components/SectionHeading";
const CONTACT_EMAIL = "info@artgarage.app";

function Section({ id, title, children }) {
  return (
    <section id={id} data-testid={`privacy-section-${id}`}>
      <SectionHeading as="h2" kicker="legal" className="mb-2">{title}</SectionHeading>
      <div className="flex flex-col gap-3 text-foreground/90">{children}</div>
    </section>
  );
}

// Shared body used by both the standalone /privacy page and the in-app legal
// modal (so agreeing during sign-up never navigates away from the form).
export default function PrivacyContent() {
  return (
    <div className="flex flex-col gap-7 font-nunito text-body leading-relaxed">
      <p className="text-muted-foreground">
        This Privacy Policy explains what information Art Garage ("Art Garage",
        "we", "us"), operated by an individual, collects, how we use it, who we share it with, and the choices
        you have. By creating an account or using Art Garage you agree to the
        practices described here. If you don't agree, please don't use the app.
      </p>

      <Section id="collect" title="Information we collect">
        <p>
          <strong>Account information.</strong> When you register we store your
          display name, email address, and a securely hashed password. We require
          email verification before your account is active.
        </p>
        <p>
          <strong>Vehicle scans.</strong> For each scan we store the photo you
          submit, the artwork we generate from it, and the recognized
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
          <strong>Your Gemini API key.</strong> If you add your own Google Gemini
          API key, we store it encrypted and use it only to send the AI requests you
          start (such as scans) to Google. It's never shown back to you or anyone
          else, and you can remove it in Settings at any time. We don't take
          payments or collect any payment details.
        </p>
      </Section>

      <Section id="use" title="How we use your information">
        <ul className="list-disc space-y-1 pl-5">
          <li>To provide the core app: recognizing vehicles, generating artwork, and running your garage, badges, routes, map, and community features.</li>
          <li>To authenticate you, keep you signed in, and protect your account (device alerts, brute-force and abuse protection).</li>
          <li>To send you transactional email: verification, password reset, welcome, security alerts, and — only if you opt in — activity digests.</li>
          <li>To run AI features with the Gemini API key you provide.</li>
          <li>To keep the service running and improving.</li>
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
          <li><strong>Google Gemini API</strong> — receives your scan photo (using your own API key) to identify the vehicle and generate its artwork and descriptions.</li>
          <li><strong>OpenAI Moderation</strong> — checks uploaded photos and text for unsafe content.</li>
          <li><strong>Resend</strong> — delivers our transactional and digest emails.</li>
          <li><strong>Emergent</strong> — hosts the app, its database and your uploaded images, and provides the AI used for app-run tasks (such as grouping news and filling encyclopedia entries when no personal key is used).</li>
          <li><strong>ipwho.is</strong> — provides an approximate location from an IP address, used only for new-device sign-in alert emails.</li>
        </ul>
      </Section>

      <Section id="cookies" title="Cookies">
        <p>
          We use strictly necessary cookies to keep you signed in and to protect
          against cross-site request forgery, plus a "remembered device" cookie for
          security alerts. We do not use third-party analytics trackers, and we
          don't show ads.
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
          information). We do not sell or share personal information for advertising.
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
          Art Garage is only for adults aged 18 and over. It is not directed to
          anyone under 18, and we do not knowingly collect their personal
          information. If you believe someone under 18 has provided us data,
          contact us and we'll remove it.
        </p>
      </Section>

      <Section id="international" title="International users">
        <p>
          We and our service providers may process and store your information in
          countries other than your own, including the United States. By using
          Art Garage you consent to this transfer, subject to the protections
          described in this policy.
        </p>
      </Section>

      <Section id="changes" title="Changes to this policy">
        <p>
          We may update this policy as the app evolves. We'll revise the "Last
          updated" date above and, for significant changes, provide a more prominent
          notice. Your continued use of Art Garage after an update means you accept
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
  );
}
