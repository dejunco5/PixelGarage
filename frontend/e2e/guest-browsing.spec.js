const { test, expect } = require('@playwright/test');

// ProtectedRoute (src/components/ProtectedRoute.jsx) has no real login wall —
// anonymous visitors render the app same as signed-in users — so these pages
// must all load with zero auth setup, matching the backend's own
// guest-readable design for /api/feed and /api/map/points.
test.describe('guest browsing (no auth)', () => {
  test('home page loads', async ({ page }) => {
    await page.goto('/home');
    await expect(page.getByTestId('home-page')).toBeVisible();
  });

  test('feed page loads', async ({ page }) => {
    await page.goto('/feed');
    await expect(page.getByTestId('feed-page')).toBeVisible();
  });

  test('map page loads', async ({ page }) => {
    await page.goto('/map');
    await expect(page.getByTestId('map-page')).toBeVisible();
  });
});
