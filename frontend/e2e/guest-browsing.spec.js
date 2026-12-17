const { test, expect } = require('@playwright/test');
const { dismissOnboarding } = require('./helpers/ui');

// ProtectedRoute (src/components/ProtectedRoute.jsx) has no real login wall —
// anonymous visitors render the app same as signed-in users — so these pages
// must all load with zero auth setup, matching the backend's own
// guest-readable design for /api/feed and the map (/api/map/view). Guests also see a
// "Demo Mode" onboarding tour + cookie banner on first visit, same as
// freshly-logged-in users (see helpers/ui.js).
test.describe('guest browsing (no auth)', () => {
  // NavigationManager.jsx: on a genuinely brand-new browser session (no
  // pg-session-started in sessionStorage — true for every fresh Playwright
  // context), the app force-redirects any non-deep-link path to /home. /feed
  // and /map aren't in its DEEP_LINK_PREFIXES allowlist, so a bare
  // page.goto('/feed') always lands on /home first. That's real, deliberate
  // product behavior (cold app open goes Home) — simulate a returning
  // session so this test can check the feed/map pages themselves rather than
  // the redirect.
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => sessionStorage.setItem('pg-session-started', '1'));
  });

  test('home page loads', async ({ page }) => {
    await page.goto('/home');
    await dismissOnboarding(page);
    await expect(page.getByTestId('home-page')).toBeVisible();
  });

  test('feed page loads', async ({ page }) => {
    await page.goto('/feed');
    await dismissOnboarding(page);
    await expect(page.getByTestId('feed-page')).toBeVisible();
  });

  test('map page loads', async ({ page }) => {
    await page.goto('/map');
    await dismissOnboarding(page);
    await expect(page.getByTestId('map-page')).toBeVisible();
  });
});
