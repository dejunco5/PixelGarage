const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

// Deliberately shallow: verifies our own code (page loads, billing toggle,
// the click handler fires without erroring) without depending on Paddle's
// actual hosted checkout overlay rendering reliably in CI, and without ever
// completing a real (even sandbox) purchase. Doesn't assert on the button's
// transient checkingOut/disabled state — SubscribePage.jsx's subscribe()
// clears it in a `finally` right after openSubscribeCheckout's promise
// settles, which can happen fast enough (success or failure) that Playwright's
// polling assertion can miss the window entirely; checking for the absence
// of the generic catch-block error toast is the robust way to confirm our
// click handler actually ran without throwing.
test('subscribe page loads, billing toggle works, and a plan button starts checkout', async ({ page }) => {
  await registerAndLogin(page);

  await page.goto('/subscribe');
  await expect(page.getByTestId('subscribe-page')).toBeVisible();

  await expect(page.getByTestId('tier-pro')).toBeVisible();
  const monthlyPrice = await page.getByTestId('tier-price-pro').innerText();

  await page.getByTestId('billing-year').click();
  await expect(page.getByTestId('tier-price-pro')).not.toHaveText(monthlyPrice);

  const proBtn = page.getByTestId('subscribe-btn-pro');
  await proBtn.click();
  await page.waitForTimeout(2000);
  await expect(page.getByText(/something went wrong/i)).not.toBeVisible();
});
