const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

// Deliberately shallow: verifies our own code (page loads, billing toggle,
// the click handler fires and enters its checking-out state) without
// depending on Paddle's actual hosted checkout overlay rendering reliably in
// CI, and without ever completing a real (even sandbox) purchase.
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
  await expect(proBtn).toBeDisabled();
});
