const { markEmailVerified } = require('./db');
const { dismissOnboarding } = require('./ui');

// Registers a fresh throwaway user via the real UI, verifies via direct Mongo
// write (mirrors backend/tests/conftest.py's register_and_verify — there's no
// UI-only way to click a real emailed link in the test runner), then logs in via the UI.
// Each caller gets its OWN account — never share one across specs, which is
// exactly the demo_client-contract-violation flakiness the backend suite hit
// this session (see memory/pixelgarage_ci_deferred.md).
async function registerAndLogin(page, { name = 'E2E Test User' } = {}) {
  const email = `e2e_${Date.now()}_${Math.random().toString(36).slice(2, 8)}@pixelgarage.io`;
  const password = `Qa${Math.random().toString(36).slice(2, 10)}!7`;

  await page.goto('/login?mode=register');
  await page.getByTestId('input-name').fill(name);
  await page.getByTestId('input-email').fill(email);
  await page.getByTestId('input-password').fill(password);
  await page.getByTestId('agree-terms-checkbox').check();
  await page.getByTestId('auth-submit').click();

  await page.getByTestId('verify-pending').waitFor();
  await markEmailVerified(email);

  await page.getByTestId('verify-back-btn').click();
  await page.getByTestId('input-email').fill(email);
  await page.getByTestId('input-password').fill(password);
  await page.getByTestId('auth-submit').click();

  await page.waitForURL('**/home');
  await dismissOnboarding(page);

  return { email, password, name };
}

module.exports = { registerAndLogin };
