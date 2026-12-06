// Playwright E2E config. Reuses the existing data-testid selectors already
// wired throughout src/ (originally built for the Emergent "qabot" agent,
// which isn't available outside that platform) rather than introducing a
// separate component-test paradigm — see memory/pixelgarage_ci_deferred.md
// for the reasoning.
const { defineConfig, devices } = require('@playwright/test');

module.exports = defineConfig({
  testDir: './e2e',
  fullyParallel: false, // each spec registers its own throwaway user; keep runs simple/serial for v1
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: process.env.CI ? [['line'], ['html', { open: 'never' }]] : 'list',
  timeout: 30_000,
  use: {
    baseURL: process.env.E2E_BASE_URL || 'http://localhost:3000',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
  // In CI, the frontend-e2e workflow starts `yarn start` itself (matching the
  // backend suite's own "start the server, then run tests against it"
  // pattern) since it needs the backend to already be up first. Locally,
  // Playwright can start it for you.
  webServer: process.env.CI ? undefined : {
    command: 'yarn start',
    url: 'http://localhost:3000',
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
