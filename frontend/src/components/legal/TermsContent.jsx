import { Link } from "react-router-dom";
import { SectionHeading } from "@/components/SectionHeading";

const CONTACT_EMAIL = "info@artgarage.app";

function Section({ id, title, children }) {
  return (
    <section id={id} data-testid={`terms-section-${id}`}>
      <SectionHeading as="h2" kicker="legal" className="mb-2">{title}</SectionHeading>
      <div className="flex flex-col gap-3 text-foreground/90">{children}</div>
    </section>
  );
}

// Shared body used by both the standalone /terms page and the in-app legal
// modal (so agreeing during sign-up never navigates away from the form).
export default function TermsContent() {
  return (
    <div className="flex flex-col gap-7 font-nunito text-body leading-relaxed">
      <p className="text-muted-foreground">
        These Terms of Service ("Terms") are a legal agreement between you and
        Art Garage ("Art Garage", "we", "us"), operated by an individual, governing your use of the
        Art Garage app and website (the "Service"). By creating an account or
        using the Service you agree to these Terms and to our{" "}
        <Link to="/privacy" className="font-semibold text-primary underline">Privacy Policy</Link>.
        If you don't agree, please don't use the Service.
      </p>

      <Section id="eligibility" title="1. Eligibility">
        <p>
          You must be at least 18 years old to use Art Garage. By using the Service you represent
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
          submit ("Your Content"). You grant Art Garage a non-exclusive, worldwide,
          royalty-free license to host, store, process, adapt (including generating
          artworks and descriptions), and display Your Content as needed to
          operate and provide the Service — including showing content you choose to
          make public in the community feed, map, spotlight, and leaderboards.
        </p>
        <p>
          You are responsible for Your Content and represent that you have the
          rights to submit it and that it doesn't violate these Terms or the rights
          of others.
        </p>
      </Section>

      <Section id="ip" title="5. Artwork, recognition &amp; intellectual property">
        <p>
          Art Garage generates original, transformative fan art for your
          personal collection. Artworks are <strong>not</strong> official merchandise
          and are <strong>not</strong> affiliated with, endorsed by, or sponsored by
          any vehicle manufacturer or brand. Vehicle names and logos belong to their
          respective owners.
        </p>
        <p>
          Vehicle recognition, artwork, and descriptions are produced by automated AI
          and may be inaccurate or incomplete. They are provided for entertainment
          and personal use, "as is," and should not be relied upon as authoritative.
        </p>
        <p>
          The Service itself — including its software, design, and branding (other
          than Your Content) — is owned by Art Garage and protected by law.
        </p>
      </Section>

      <Section id="free" title="6. Free service &amp; your own AI key">
        <p>
          Art Garage is free to use. We don't sell plans or subscriptions and we
          don't take payments or collect any payment details.
        </p>
        <p>
          AI features such as vehicle recognition, artwork generation and vehicle
          write-ups run on <strong>your own Google Gemini API key</strong>, which you
          add in{" "}
          <Link to="/settings" className="font-semibold text-primary underline">Settings → AI &amp; API</Link>.
          Your use of that key is between you and Google and is subject to Google's
          own terms, pricing and usage limits; any charges Google applies to your
          key are your responsibility. We store your key encrypted, use it only to
          make the AI requests you start, and you can remove it at any time.
        </p>
      </Section>

      <Section id="ads" title="7. Advertising">
        <p>Art Garage doesn't show ads.</p>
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
          The Service integrates third-party providers (including Emergent, Google, OpenAI,
          Resend, and mapping providers). We're not responsible for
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
          To the maximum extent permitted by law, Art Garage will not be liable for
          any indirect, incidental, special, consequential, or punitive damages, or
          loss of data, arising from your use of the Service. Our total liability for
          any claim relating to the Service will not exceed US $25.
        </p>
      </Section>

      <Section id="indemnity" title="13. Indemnification">
        <p>
          You agree to indemnify and hold Art Garage harmless from claims, damages,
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
  );
}
