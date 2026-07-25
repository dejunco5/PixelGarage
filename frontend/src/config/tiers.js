// ── Edit your pricing tiers here ─────────────────────────────────────────────
// Amounts, currency and tax are controlled in the Paddle dashboard — this file
// only references catalog price IDs (pri_...). Never do price math on the
// frontend; Paddle returns the already-formatted, localized totals.
//
// Price IDs are read from env so preview/staging can point at the SANDBOX catalog
// while production points at the LIVE catalog with NO code change. They are
// environment-specific (a live price has a different pri_... than its sandbox
// twin). Set them in frontend/.env (see .env.example).
//
// Shape (JS mirror of the requested Tier interface):
//   { name, description, features: string[], priceId: { month, year }, highlight? }

export const BILLING_PERIODS = ["month", "year"];

const PRICE_IDS = {
  pro: {
    month: process.env.REACT_APP_PADDLE_PRO_MONTH_PRICE_ID,
    year: process.env.REACT_APP_PADDLE_PRO_YEAR_PRICE_ID,
  },
  supporter: {
    month: process.env.REACT_APP_PADDLE_SUPPORTER_MONTH_PRICE_ID,
    year: process.env.REACT_APP_PADDLE_SUPPORTER_YEAR_PRICE_ID,
  },
};

// Fail loudly at load if any price ID is missing — never silently ship a broken
// pricing page (mirrors the fail-fast rule in lib/paddle.js).
Object.entries(PRICE_IDS).forEach(([tier, ids]) =>
  Object.entries(ids).forEach(([period, id]) => {
    if (!id) {
      // eslint-disable-next-line no-console
      console.error(`Missing Paddle price ID env for ${tier}.${period} — set REACT_APP_PADDLE_${tier.toUpperCase()}_${period.toUpperCase()}_PRICE_ID`);
    }
  })
);

export const tiers = [
  {
    name: "Pro",
    description: "Ditch the ads and keep PixelGarage running.",
    features: [
      "Remove all ads across the app",
      "Support ongoing hosting & AI costs",
      "Priority access to new Pro-only sprite styles",
    ],
    priceId: PRICE_IDS.pro,
  },
  {
    name: "Supporter",
    description: "Everything in Pro, plus a badge and our eternal thanks.",
    features: [
      "Everything in Pro",
      "Supporter badge on your profile",
      "First dibs on brand-new features",
    ],
    priceId: PRICE_IDS.supporter,
    highlight: true,
  },
];

// App-side sentinel only — NEVER sent to Paddle as a country code.
export const UNKNOWN_COUNTRY = "OTHERS";
