const { test, expect } = require('@playwright/test');
const { registerAndLogin } = require('./helpers/auth');

// Mocks /api/news so the spec doesn't depend on live third-party RSS feeds
// being reachable from the test runner.
const MOCK_ARTICLES = [
  {
    id: 'mock1',
    title: 'Concept EV unveiled at motor show',
    link: 'https://example.com/articles/mock1',
    image: 'https://example.com/images/mock1.jpg',
    source: 'Example Motors',
    source_id: 'examplemotors',
    published_at: '2026-08-01T12:00:00+00:00',
  },
];

test('News tab loads and links out to the source article', async ({ page }) => {
  await page.route('**/api/news', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ articles: MOCK_ARTICLES }) })
  );

  await registerAndLogin(page);

  await page.goto('/feed');
  await expect(page.getByTestId('feed-page')).toBeVisible();

  await page.getByTestId('community-view-news').click();
  await expect(page.getByTestId('news-panel')).toBeVisible();

  const card = page.getByTestId('news-card-mock1');
  await expect(card).toBeVisible();
  await expect(card).toHaveAttribute('href', MOCK_ARTICLES[0].link);
  await expect(card).toHaveAttribute('target', '_blank');
});

test('News tab shows an empty state when no articles are returned', async ({ page }) => {
  await page.route('**/api/news', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ articles: [] }) })
  );

  await registerAndLogin(page);

  await page.goto('/feed?view=news');
  await expect(page.getByTestId('news-empty')).toBeVisible();
});
