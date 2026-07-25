import { initializePaddle } from "@paddle/paddle-js";

let paddlePromise = null;
let completeHandler = null;

function getPaddle() {
  if (!paddlePromise) {
    paddlePromise = initializePaddle({
      environment: process.env.REACT_APP_PADDLE_ENV === "production" ? "production" : "sandbox",
      token: process.env.REACT_APP_PADDLE_CLIENT_TOKEN,
      eventCallback: (event) => {
        // Client callback is for UI only — entitlements are granted server-side
        // by the verified webhook, never here.
        if (event?.name === "checkout.completed" && completeHandler) {
          const cb = completeHandler;
          completeHandler = null;
          cb();
        }
      },
    });
  }
  return paddlePromise;
}

/** Open the Paddle overlay for a server-created transaction. */
export async function openPaddleCheckout(transactionId, onComplete) {
  const paddle = await getPaddle();
  completeHandler = onComplete || null;
  paddle.Checkout.open({ transactionId });
}
