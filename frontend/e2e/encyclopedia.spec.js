const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

// Mocks /api/encyclopedia* so the spec doesn't depend on real scanned-vehicle
// data existing in the dev DB — same convention as news.spec.js's /api/news mock.
const MOCK_ENTRY = {
  key: 'ford|mustang|2015-2023|s550|gt',
  make: 'Ford',
  model: 'Mustang',
  trim: 'GT',
  generation: 'S550',
  year_range: '2015-2023',
  vehicle_type: 'Car',
  fun_fact: 'The GT trim comes with a 5.0L V8.',
  image: null,
};

const MOCK_DETAIL = {
  ...MOCK_ENTRY,
  summary: 'A test summary about the Ford Mustang GT.',
  specs: [{ label: 'Horsepower', value: '460 hp' }],
  fun_facts: ['The GT trim comes with a 5.0L V8.', 'A second fun fact.'],
};

function mockEncyclopediaApi(page) {
  return page.route('**/api/encyclopedia**', async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;

    if (path.endsWith('/suggest')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(['Ford', 'Ford Mustang']) });
    }
    if (path.endsWith('/type-counts')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ total: 1, counts: { Car: 1 } }) });
    }
    if (path.endsWith('/make-counts')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ total: 1, counts: { Ford: 1 } }) });
    }
    if (path.endsWith('/encyclopedia/community')) {
      // "Spotted in the community" on entry pages: answer with a list, not the entry detail.
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ vehicles: [], total: 0 }) });
    }
    if (path === '/api/encyclopedia') {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([MOCK_ENTRY]) });
    }
    // /api/encyclopedia/{key}
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(MOCK_DETAIL) });
  });
}

test('Encyclopedia tab loads and a card links to its detail page', async ({ page }) => {
  await mockEncyclopediaApi(page);
  await registerAndLogin(page);

  await page.goto('/feed?view=encyclopedia');
  await expect(page.getByTestId('encyclopedia-browser')).toBeVisible();

  const card = page.getByTestId(`encyclopedia-card-${MOCK_ENTRY.key}`);
  await expect(card).toBeVisible();
  await expect(card).toContainText('Ford Mustang');

  await card.click();
  await expect(page).toHaveURL(new RegExp(`/encyclopedia/${encodeURIComponent(MOCK_ENTRY.key)}`));
  await expect(page.getByTestId('encyclopedia-detail')).toBeVisible();
  await expect(page.getByTestId('encyclopedia-community-empty')).toBeVisible();
  await expect(page.getByText('460 hp')).toBeVisible();
  await expect(page.getByText('A second fun fact.')).toBeVisible();
});

test('Direct navigation to an encyclopedia detail URL renders correctly', async ({ page }) => {
  await mockEncyclopediaApi(page);
  await registerAndLogin(page);

  await page.goto(`/encyclopedia/${encodeURIComponent(MOCK_ENTRY.key)}`);
  await expect(page.getByTestId('encyclopedia-detail')).toBeVisible();
  await expect(page.getByText('A test summary about the Ford Mustang GT.')).toBeVisible();
});

test('Encyclopedia tab shows an empty state when nothing matches', async ({ page }) => {
  await page.route('**/api/encyclopedia**', async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    if (path.endsWith('/type-counts') || path.endsWith('/make-counts')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ total: 0, counts: {} }) });
    }
    if (path.endsWith('/suggest')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([]) });
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([]) });
  });
  await registerAndLogin(page);

  await page.goto('/feed?view=encyclopedia');
  await expect(page.getByTestId('encyclopedia-empty')).toBeVisible();
});
