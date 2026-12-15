const path = require('path');
const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

// Uses the committed fixture photo the backend suite uses (backend/tests/fixtures/car.jpg).
// A brand-new member has no Gemini key, so Capture defaults to "Enter details myself"
// (the AI scan path needs the member's own key and is covered by the backend suite).
const CAR_PHOTO = path.join(__dirname, '..', '..', 'backend', 'tests', 'fixtures', 'car.jpg');

test('add a photo with its details and see it in the garage', async ({ page }) => {
  await registerAndLogin(page);

  await page.goto('/scan');
  await page.getByTestId('dropzone').click();
  await page.getByTestId('file-input').setInputFiles(CAR_PHOTO);
  await page.getByTestId('upload-rights-checkbox').check();
  await page.getByTestId('capture-mode-manual').click();

  await page.getByTestId('manual-make').fill('Honda');
  await page.getByTestId('manual-model').fill('Civic');
  const save = page.getByTestId('manual-save-btn');
  await expect(save).toBeEnabled();
  const [resp] = await Promise.all([
    page.waitForResponse((r) => r.url().includes('/api/capture/manual')),
    save.click(),
  ]);
  expect(resp.status()).toBe(200);

  await expect(page.getByTestId('result-view')).toBeVisible({ timeout: 15_000 });
  await page.getByTestId('collect-btn').click();
  // Collecting locks the details, so the app asks to confirm first.
  await expect(page.getByTestId('collect-confirm-dialog')).toBeVisible();
  const [collected] = await Promise.all([
    page.waitForResponse((r) => r.url().includes('/collect')),
    page.getByTestId('collect-confirm-ok').click(),
  ]);
  expect(collected.status(), await collected.text()).toBe(200);
  await page.waitForURL('**/garage');
  await expect(page.locator('[data-testid^="gallery-card-"]').first()).toBeVisible({ timeout: 15_000 });
  await expect(page.locator('[data-testid^="gallery-card-"]').first()).toContainText(/Honda|Civic/i);
});
