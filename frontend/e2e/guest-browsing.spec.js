const { test, expect } = require('@playwright/test');
const { dismissOnboarding } = require('./helpers/ui');

// ProtectedRoute (src/components/ProtectedRoute.jsx) has no real login wall —
// anonymous visitors render the app same as signed-in users — so these pages
// must all load with zero auth setup, matching the backend's own
// guest-readable design for /api/feed and /api/map/points. Guests also see a
// "Demo Mode" onboarding tour + cookie banner on first visit, same as
// freshly-logged-in users (see helpers/ui.js).
test.describe('guest browsing (no auth)', () => {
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
