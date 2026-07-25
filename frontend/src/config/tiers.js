// ── Edit your pricing tiers here ─────────────────────────────────────────────
// `priceId` values are Paddle catalog price IDs (pri_...). Amounts, currency and
// tax are controlled in the Paddle dashboard — this file only references the IDs.
// To change a price, edit it in Paddle (or create a new price) and paste its
// pri_... id below. Never do price math on the frontend; Paddle returns the
// already-formatted, localized totals.
//
// Shape (JS mirror of the requested Tier interface):
//   { name, description, features: string[], priceId: { month, year }, highlight? }

export const BILLING_PERIODS = ["month", "year"];

export const tiers = [
  {
    name: "Pro",
    description: "Ditch the ads and keep PixelGarage running.",
    features: [
      "Remove all ads across the app",
      "Support ongoing hosting & AI costs",
      "Priority access to new Pro-only sprite styles",
    ],
    priceId: {
      month: "pri_01kydmjvqsj1744kpnmy2n5546",
      year: "pri_01kydmjvwh1v3a8hwv282me76q",
    },
  },
  {
    name: "Supporter",
    description: "Everything in Pro, plus a badge and our eternal thanks.",
    features: [
      "Everything in Pro",
      "Supporter badge on your profile",
      "First dibs on brand-new features",
    ],
    priceId: {
      month: "pri_01kydmjw08wrxm7ma0zyv1fbd0",
      year: "pri_01kydmjw47g4w52nbgck8ty6fc",
    },
    highlight: true,
  },
];

// App-side sentinel only — NEVER sent to Paddle as a country code.
export const UNKNOWN_COUNTRY = "OTHERS";
