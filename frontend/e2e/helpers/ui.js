// Every fresh browser context (guest or freshly-logged-in) hits a first-visit
// onboarding tour (WelcomeTour.jsx / DemoTour.jsx) and a cookie-consent
// banner (ConsentBanner.jsx) — both real Radix Dialog/overlay UI, not test
// artifacts. They're gated on localStorage flags a real browser would only
// see once, but every Playwright test starts with a clean context, so they
// appear every single time and block all pointer interaction underneath
// (z-50 backdrop) until dismissed. Call this after any fresh page load.
async function dismissOnboarding(page) {
  const tour = page.getByTestId('welcome-tour').or(page.getByTestId('demo-tour'));
  // locator.isVisible() checks the CURRENT state immediately — it does not
  // wait/retry the way waitFor()/toBeVisible() do, so a timeout option on it
  // is a no-op. The tour can mount a moment after the URL settles (Layout.jsx
  // renders it as a child effect), so an immediate isVisible() check can miss
  // it entirely, skip dismissal, and then the tour appears right as a later
  // step tries to click through it. waitFor() actually polls.
  const tourAppeared = await tour.waitFor({ state: 'visible', timeout: 3000 }).then(() => true).catch(() => false);
  if (tourAppeared) {
    const tourSkip = page.getByTestId('welcome-tour-skip').or(page.getByTestId('demo-tour-skip'));
    await tourSkip.click();
    // Radix Dialog's exit transition keeps the full-screen overlay in the DOM
    // (intercepting clicks) for a moment after Skip fires — wait for the
    // dialog itself to actually detach, not just for the click to register.
    await tour.waitFor({ state: 'hidden', timeout: 5000 }).catch(() => {});
  }
  const consentAccept = page.getByTestId('consent-accept');
  const consentAppeared = await consentAccept.waitFor({ state: 'visible', timeout: 3000 }).then(() => true).catch(() => false);
  if (consentAppeared) {
    await consentAccept.click();
    await consentAccept.waitFor({ state: 'hidden', timeout: 5000 }).catch(() => {});
  }
}

module.exports = { dismissOnboarding };
