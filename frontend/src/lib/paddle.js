import { initializePaddle } from "@paddle/paddle-js";

// Never guess the Paddle account — read env and fail loudly if misconfigured.
const ENV = process.env.REACT_APP_PADDLE_ENV;
const TOKEN = process.env.REACT_APP_PADDLE_CLIENT_TOKEN;

let paddlePromise = null;
let completeHandler = null;
let pwCustomerId = null; // Paddle customer id (ctm_...) for Retain; set from auth

/** Set the signed-in user's Paddle customer id BEFORE first checkout so Retain
 *  (dunning/cancellation) works. Must be the Paddle ctm_ id, not our id/email. */
export function setPaddleCustomer(id) {
  pwCustomerId = id || null;
}

function getPaddle() {
  if (!paddlePromise) {
    if (ENV !== "sandbox" && ENV !== "production") {
      throw new Error(
        `REACT_APP_PADDLE_ENV must be 'sandbox' or 'production' (got '${ENV}'). Refusing to default.`
      );
    }
    if (!TOKEN) {
      throw new Error("REACT_APP_PADDLE_CLIENT_TOKEN is not set.");
    }
    const opts = {
      environment: ENV,
      token: TOKEN,
      eventCallback: (event) => {
        // Client callback is UI-only — entitlements are granted server-side by the
        // verified webhook, never here.
        if (event?.name === "checkout.completed" && completeHandler) {
          const cb = completeHandler;
          completeHandler = null;
          cb();
        }
      },
    };
    // Retain: identify the logged-in Paddle customer when we know them.
    if (pwCustomerId) opts.pwCustomer = { id: pwCustomerId };
    paddlePromise = initializePaddle(opts);
  }
  return paddlePromise;
}

/**
 * Country-localized price preview.
 * @param items [{ priceId, quantity }]
 * @param countryCode optional ISO code; omit to let Paddle auto-detect from IP.
 */
export async function previewPrices(items, countryCode) {
  const paddle = await getPaddle();
  const req = { items };
  if (countryCode) req.address = { countryCode };
  return paddle.PricePreview(req);
}

/** Open a one-page overlay checkout for a single recurring price. */
export async function openSubscribeCheckout({ priceId, email, customData, successUrl, onComplete }) {
  const paddle = await getPaddle();
  completeHandler = onComplete || null;
  const opts = {
    items: [{ priceId, quantity: 1 }],
    settings: {
      displayMode: "overlay",
      variant: "one-page",
      ...(successUrl ? { successUrl } : {}),
    },
  };
  if (email) opts.customer = { email };
  if (customData) opts.customData = customData;
  paddle.Checkout.open(opts);
}

/** Legacy one-time checkout (kept for ManageMembership). */
export async function openPaddleCheckout(transactionId, onComplete) {
  const paddle = await getPaddle();
  completeHandler = onComplete || null;
  paddle.Checkout.open({ transactionId });
}
