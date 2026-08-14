const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');
const { promoteToAdmin } = require('./helpers/db');

// Mocks /api/admin/news-sources* so the spec doesn't mutate real Mongo state
// or depend on live third-party RSS feeds — same convention as news.spec.js's
// /api/news mock. One stateful in-memory list backs all the CRUD/reorder
// routes registered under a single page.route matcher.
function mockNewsSourcesApi(page) {
  let sources = [
    { id: 'motor1', name: 'Motor1', url: 'https://motor1.example/feed', sort_order: 0, enabled: true },
    { id: 'thedrive', name: 'The Drive', url: 'https://thedrive.example/feed', sort_order: 1, enabled: true },
  ];

  return page.route('**/api/admin/news-sources**', async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const method = req.method();
    const path = url.pathname;

    if (path.endsWith('/reorder') && method === 'POST') {
      const { order } = req.postDataJSON();
      sources = order
        .map((id, i) => ({ ...sources.find((s) => s.id === id), sort_order: i }))
        .concat(sources.filter((s) => !order.includes(s.id)));
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true }) });
    }

    if (path.endsWith('/delete') && method === 'POST') {
      const id = path.split('/').slice(-2, -1)[0];
      sources = sources.filter((s) => s.id !== id);
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true }) });
    }

    if (path === '/api/admin/news-sources' && method === 'GET') {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(sources) });
    }

    if (path === '/api/admin/news-sources' && method === 'POST') {
      const body = req.postDataJSON();
      const id = body.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
      const doc = { id, name: body.name, url: body.url, sort_order: sources.length, enabled: true };
      sources.push(doc);
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(doc) });
    }

    // POST /api/admin/news-sources/{id} — update
    if (method === 'POST') {
      const id = path.split('/').pop();
      const body = req.postDataJSON();
      const existing = sources.find((s) => s.id === id);
      if (!existing) return route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ detail: 'Unknown source.' }) });
      Object.assign(existing, body);
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(existing) });
    }

    return route.continue();
  });
}

async function goToNewsSourcesTab(page) {
  const { email } = await registerAndLogin(page);
  await promoteToAdmin(email);
  await page.goto('/admin?tab=news-sources');
  await expect(page.getByTestId('admin-news-sources-panel')).toBeVisible();
}

test('lists seeded sources and adds a new one', async ({ page }) => {
  await mockNewsSourcesApi(page);
  await goToNewsSourcesTab(page);

  await expect(page.getByTestId('admin-news-sources-row-motor1')).toBeVisible();
  await expect(page.getByTestId('admin-news-sources-row-thedrive')).toBeVisible();

  await page.getByTestId('admin-news-sources-add-name').fill('Carscoops');
  await page.getByTestId('admin-news-sources-add-url').fill('https://carscoops.example/feed');
  await page.getByTestId('admin-news-sources-add').click();

  await expect(page.getByTestId('admin-news-sources-row-carscoops')).toBeVisible();
});

test('edits a source inline', async ({ page }) => {
  await mockNewsSourcesApi(page);
  await goToNewsSourcesTab(page);

  await page.getByTestId('admin-news-sources-edit-motor1').click();
  const row = page.getByTestId('admin-news-sources-row-motor1');
  await row.getByPlaceholder('Name').fill('Motor1 Renamed');
  await row.getByTestId('admin-news-sources-save-motor1').click();

  await expect(row).toContainText('Motor1 Renamed');
});

test('deletes a source with confirmation', async ({ page }) => {
  await mockNewsSourcesApi(page);
  await goToNewsSourcesTab(page);

  await page.getByTestId('admin-news-sources-delete-thedrive').click();
  await page.getByRole('button', { name: /remove source/i }).click();

  await expect(page.getByTestId('admin-news-sources-row-thedrive')).not.toBeVisible();
});

test('reorders sources with up/down buttons', async ({ page }) => {
  await mockNewsSourcesApi(page);
  await goToNewsSourcesTab(page);

  const rows = page.locator('[data-testid^="admin-news-sources-row-"]');
  await expect(rows.first()).toHaveAttribute('data-testid', 'admin-news-sources-row-motor1');

  await page.getByTestId('admin-news-sources-down-motor1').click();
  await expect(rows.first()).toHaveAttribute('data-testid', 'admin-news-sources-row-thedrive');
});
