const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

test('register, verify, log in, land authenticated, then log out', async ({ page }) => {
  await registerAndLogin(page);

  await expect(page).toHaveURL(/\/home$/);

  // logout-btn lives inside the account dropdown/drawer (Layout.jsx) — it
  // isn't visible until user-menu-btn opens it.
  await page.getByTestId('user-menu-btn').click();
  await page.getByTestId('logout-btn').click();
  // Layout.jsx navigates to /home (not /login) on logout — there's no login
  // wall (ProtectedRoute), so a guest just lands back on the public home page.
  await page.waitForURL('**/home');
  await expect(page.getByTestId('logout-btn')).not.toBeVisible();
});
