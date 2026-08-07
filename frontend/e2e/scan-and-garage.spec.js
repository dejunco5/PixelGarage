const path = require('path');
const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

// Reuses the same fixture photo the backend suite already uses
// (backend/tests/test_iter111_google_gemini_scan.py's own car image), and
// relies on the backend's FAKE_AI toggle for a deterministic recognition
// result (Honda Civic) — see backend/services/gemini_client.py.
const CAR_PHOTO = path.join(__dirname, '..', '..', 'test_reports', 'car.jpg');

test('scan a photo, collect it, and see it in the garage', async ({ page }) => {
  await registerAndLogin(page);

  await page.goto('/scan');
  await page.getByTestId('dropzone').click();
  await page.getByTestId('file-input').setInputFiles(CAR_PHOTO);
  await page.getByTestId('upload-rights-checkbox').check();

  const analyzeBtn = page.getByTestId('scan-analyze-btn');
  await expect(analyzeBtn).toBeEnabled();
  await analyzeBtn.click();

  // FAKE_AI makes the backend job resolve almost instantly, but the frontend
  // polls on a fixed 2s interval (ScanPage.jsx) before its first check.
  await expect(page.getByTestId('result-view')).toBeVisible({ timeout: 15_000 });
  await expect(page.getByTestId('result-title')).toContainText(/Honda|Civic/i);

  await page.getByTestId('collect-btn').click();
  await page.waitForURL('**/garage');

  await expect(page.locator('[data-testid^="gallery-card-"]').first()).toBeVisible();
});
