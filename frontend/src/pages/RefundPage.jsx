import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { LOGO_SRC } from "@/lib/appEnv";

const CONTACT_EMAIL = "info@pixelgarage.net";

function Section({ id, title, children }) {
  return (
    <section id={id} data-testid={`refund-section-${id}`}>
      <h2 className="mb-2 font-fredoka text-xl font-semibold text-foreground">{title}</h2>
      <div className="flex flex-col gap-3 text-foreground/90">{children}</div>
    </section>
  );
}

export default function RefundPage() {
  return (
    <div className="min-h-screen bg-background px-4 py-10" data-testid="refund-page">
      <div className="mx-auto max-w-3xl">
        <div className="mb-8 flex items-center justify-between">
          <Link to="/home" className="flex items-center gap-2" data-testid="refund-logo-link">
            <img
              src={LOGO_SRC}
              alt="PixelGarage"
              data-testid="refund-logo-img"
              className="h-9 w-9 rounded-xl border-2 border-border object-cover"
            />
            <span className="font-fredoka text-lg font-bold tracking-tight text-foreground">
              Pixel<span className="text-primary">Garage</span>
            </span>
          </Link>
          <Link
            to="/home"
            className="flex items-center gap-2 font-fredoka text-sm font-medium text-primary hover:opacity-70"
            data-testid="refund-back-link"
          >
            <ArrowLeft className="h-4 w-4" /> Back to app
          </Link>
        </div>

        <h1 className="font-fredoka text-4xl font-bold tracking-tight text-foreground">
          Refund &amp; Cancellation Policy
        </h1>
        <p className="mt-2 font-nunito text-sm text-muted-foreground">Last updated: July 26, 2026</p>

        <div className="mt-8 flex flex-col gap-7 font-nunito text-sm leading-relaxed">
          <p className="text-muted-foreground">
            This policy explains how billing, cancellations and refunds work for
            PixelGarage <strong>Pro</strong> and <strong>Supporter</strong> subscriptions.
            Payments and refunds are handled by <strong>Paddle</strong>, our Merchant of
            Record. This policy is part of our{" "}
            <Link to="/terms" className="font-semibold text-primary underline">Terms of Service</Link>.
          </p>

          <Section id="subscriptions" title="1. Subscriptions & renewals">
            <p>
              Pro and Supporter are recurring subscriptions billed monthly or yearly, as
              chosen at checkout. They <strong>automatically renew</strong> at the end of
              each billing period at the then-current price until cancelled. Applicable
              sales tax/VAT is shown at checkout and added by Paddle where required.
            </p>
          </Section>

          <Section id="cancellation" title="2. Cancelling your subscription">
            <p>
              You can cancel at any time from{" "}
              <Link to="/settings" className="font-semibold text-primary underline">Settings → Membership</Link>,
              which opens your secure Paddle billing portal, or by emailing{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>.
              Cancelling stops future renewals; your benefits remain active until the end
              of the period you've already paid for. We don't pro-rate or refund the
              unused part of a period except as described below.
            </p>
          </Section>

          <Section id="guarantee" title="3. 30-day money-back guarantee">
            <p>
              We want you to be happy. If you're not satisfied, you may request a{" "}
              <strong>full refund within 30 days</strong> of a subscription payment —
              including your first payment and each renewal charge. Just contact us at{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>{" "}
              from your account email and we'll process it, no questions asked.
            </p>
          </Section>

          <Section id="statutory" title="4. Your statutory rights">
            <p>
              Nothing here limits any non-waivable rights you have under local law,
              including the <strong>14-day right of withdrawal</strong> that applies to
              many customers under Paddle's{" "}
              <a
                href="https://www.paddle.com/legal/buyer-terms"
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-primary underline"
              >
                Buyer Terms
              </a>
              . Where your statutory rights give you more than this policy, your statutory
              rights apply.
            </p>
          </Section>

          <Section id="how" title="5. How refunds are issued">
            <p>
              Approved refunds are returned by Paddle to your original payment method.
              Processing times depend on your bank or card issuer, but funds typically
              appear within 5–10 business days. You'll receive email confirmation from
              Paddle when a refund is issued.
            </p>
          </Section>

          <Section id="contact" title="6. Contact">
            <p>
              Questions about billing, a charge, or a refund? Email{" "}
              <a href={`mailto:${CONTACT_EMAIL}`} className="font-semibold text-primary underline">{CONTACT_EMAIL}</a>{" "}
              and we'll help.
            </p>
          </Section>
        </div>
      </div>
    </div>
  );
}
