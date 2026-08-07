// Every fresh browser context (guest or freshly-logged-in) hits a first-visit
// onboarding tour (WelcomeTour.jsx / DemoTour.jsx) and a cookie-consent
// banner (ConsentBanner.jsx) — both real Radix Dialog/overlay UI, not test
// artifacts. They're gated on localStorage flags a real browser would only
// see once, but every Playwright test starts with a clean context, so they
// appear every single time and block all pointer interaction underneath
// (z-50 backdrop) until dismissed. Call this after any fresh page load.
async function dismissOnboarding(page) {
  const tourSkip = page.getByTestId('welcome-tour-skip').or(page.getByTestId('demo-tour-skip'));
  if (await tourSkip.isVisible({ timeout: 3000 }).catch(() => false)) {
    await tourSkip.click();
  }
  const consentAccept = page.getByTestId('consent-accept');
  if (await consentAccept.isVisible({ timeout: 3000 }).catch(() => false)) {
    await consentAccept.click();
  }
}

module.exports = { dismissOnboarding };
