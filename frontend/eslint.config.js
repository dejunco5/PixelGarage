// Flat config (ESLint 9+). The project already depended on eslint + these
// plugins but never had a config file to activate them — `eslint src` failed
// outright with "couldn't find an eslint.config.js" until this was added.
const js = require("@eslint/js");
const globals = require("globals");
const react = require("eslint-plugin-react");
const reactHooks = require("eslint-plugin-react-hooks");
const jsxA11y = require("eslint-plugin-jsx-a11y");
const importPlugin = require("eslint-plugin-import");

// This is the codebase's first-ever lint run (219 files, never linted before
// despite the plugins being installed) — it surfaced ~90 real but
// non-blocking findings (mostly jsx-a11y gaps + a handful of unused vars).
// Downgrading their severity to "warn" here lets `eslint src` exit 0 and
// actually be run by `yarn lint` now, as a backlog to work through over time,
// rather than blocking on a large separate cleanup pass first. True
// correctness rules (from @eslint/js's recommended set — undefined vars,
// duplicate keys, etc.) stay at "error".
function downgradeToWarn(rules) {
  const out = {};
  for (const [rule, severity] of Object.entries(rules)) {
    const isError = severity === "error" || severity === 2 || (Array.isArray(severity) && (severity[0] === "error" || severity[0] === 2));
    out[rule] = isError ? "warn" : severity;
  }
  return out;
}

module.exports = [
  js.configs.recommended,
  {
    files: ["src/**/*.{js,jsx}"],
    languageOptions: {
      ecmaVersion: 2021,
      sourceType: "module",
      parserOptions: { ecmaFeatures: { jsx: true } },
      globals: { ...globals.browser, ...globals.node },
    },
    plugins: {
      react,
      "react-hooks": reactHooks,
      "jsx-a11y": jsxA11y,
      import: importPlugin,
    },
    rules: {
      ...downgradeToWarn(react.configs.recommended.rules),
      ...downgradeToWarn(reactHooks.configs.recommended.rules),
      ...downgradeToWarn(jsxA11y.configs.recommended.rules),
      "react/react-in-jsx-scope": "off", // React 17+ new JSX transform
      "react/prop-types": "off",
      // Purely cosmetic — an unescaped apostrophe/quote in JSX text renders
      // fine in the browser and indicates nothing broken. Was 106 of the 197
      // issues the first lint run surfaced; not worth a sweep-the-whole-app
      // PR just to satisfy it.
      "react/no-unescaped-entities": "off",
      "no-unused-vars": "warn",
      // shadcn/ui's <Input> forwards all props onto a real native <input>
      // (see components/ui/input.jsx) — jsx-a11y/label-has-associated-control
      // only recognizes native form elements as "controls" by default, so a
      // <label> wrapping <Input> reads as unassociated without this.
      "jsx-a11y/label-has-associated-control": ["warn", { controlComponents: ["Input"] }],
    },
    settings: {
      react: { version: "detect" },
    },
  },
  // Per-file exceptions for genuine false positives / deliberate UX choices
  // (documented inline at each site). Kept as config overrides rather than
  // inline `eslint-disable` comments: CRA's OWN separate, built-in ESLint
  // pass (react-scripts, used by `craco build`/`start`) doesn't have the
  // jsx-a11y plugin loaded at all, so an inline disable comment referencing
  // `jsx-a11y/*` makes THAT pass hard-error with "Definition for rule ...
  // was not found" — unrelated to (and not fixable by) this file's own
  // warn/error severities. Config-level overrides are only consulted by
  // `eslint src` (this file), so CRA's build-time pass never sees them.
  {
    files: ["src/components/HomeBanner.jsx", "src/components/Layout.jsx"],
    plugins: { "jsx-a11y": jsxA11y },
    rules: {
      "jsx-a11y/no-noninteractive-element-interactions": "off",
      "jsx-a11y/click-events-have-key-events": "off",
    },
  },
  {
    files: [
      "src/components/ReactionBar.jsx",
      "src/components/ReportDialog.jsx",
      "src/components/RouteSaveDialog.jsx",
    ],
    plugins: { "jsx-a11y": jsxA11y },
    rules: {
      "jsx-a11y/click-events-have-key-events": "off",
      "jsx-a11y/no-static-element-interactions": "off",
    },
  },
  {
    files: ["src/pages/admin/shared.jsx"],
    plugins: { "jsx-a11y": jsxA11y },
    rules: {
      "jsx-a11y/no-static-element-interactions": "off",
      "jsx-a11y/no-noninteractive-tabindex": "off",
    },
  },
  {
    files: ["src/pages/AuthPage.jsx"],
    plugins: { "jsx-a11y": jsxA11y },
    rules: { "jsx-a11y/no-autofocus": "off" },
  },
  {
    ignores: ["build/**", "node_modules/**", "e2e/**", "craco.config.js", "playwright.config.js"],
  },
];
