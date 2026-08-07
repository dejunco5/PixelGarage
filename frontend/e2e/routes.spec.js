const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

// Uses "manual" mode (tap the map to drop waypoints) rather than "live" GPS
// mode: live mode needs the browser Geolocation API to report genuinely
// different coordinates over time to accumulate 2+ points before Stop &
// Save is allowed (RouteRecordPage.jsx: handleStop rejects <2 points), which
// a single mocked/fixed geolocation position can't produce. Manual mode
// reaches the same save flow deterministically with plain clicks.
test('record a route manually, save it, and view its detail page', async ({ page }) => {
  await registerAndLogin(page);

  await page.goto('/routes/new?mode=manual');
  await expect(page.getByTestId('route-record-page')).toBeVisible();

  // .leaflet-container only — the earlier [class*="map"] fallback matched a
  // lucide-map icon SVG elsewhere on the page instead of the actual map.
  const map = page.locator('.leaflet-container').first();
  await map.click({ position: { x: 120, y: 120 } });
  await map.click({ position: { x: 220, y: 180 } });

  const saveBtn = page.getByTestId('route-save-btn');
  await expect(saveBtn).toBeEnabled();
  await saveBtn.click();

  await expect(page.getByTestId('route-save-dialog')).toBeVisible();
  await page.getByTestId('route-name-input').fill('E2E Test Route');
  await page.getByTestId('route-save-submit').click();

  await page.waitForURL(/\/routes\/.+/);
  await expect(page.getByTestId('route-detail-page')).toBeVisible();
});
