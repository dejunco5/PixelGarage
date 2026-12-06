import {
  createContext, useContext, useState, useEffect, useCallback, useMemo,
} from "react";
import { normalizeTheme, themeMode } from "@/lib/themes";

const ThemeContext = createContext(null);

export const useTheme = () => useContext(ThemeContext);

const DEFAULT_LIGHT = "sunny";
const DEFAULT_DARK = "midnight";

const media = () => window.matchMedia("(prefers-color-scheme: dark)");

function readSlot(key, mode, fallback) {
  const id = normalizeTheme(localStorage.getItem(key));
  return id && themeMode(id) === mode ? id : fallback;
}

export function ThemeProvider({ children }) {
  const [auto, setAutoState] = useState(() => localStorage.getItem("pg-theme-auto") === "true");
  const [lightTheme, setLight] = useState(() => readSlot("pg-theme-light", "light", DEFAULT_LIGHT));
  const [darkTheme, setDark] = useState(() => readSlot("pg-theme-dark", "dark", DEFAULT_DARK));
  const [manual, setManual] = useState(() => normalizeTheme(localStorage.getItem("pg-theme")) || DEFAULT_LIGHT);
  const [systemDark, setSystemDark] = useState(() => media().matches);

  // ---- Seasonal holiday auto-theme -------------------------------------
  const [holiday, setHoliday] = useState(null); // {id,label,effect} | null
  const [coverage, setCoverage] = useState(null); // {coverage_until, needs_refresh, current_year}
  const [holidayOff, setHolidayOffState] = useState(
    () => localStorage.getItem("pg-holiday-off") === "true"
  );
  const [dismissed, setDismissed] = useState(() => localStorage.getItem("pg-holiday-dismiss") || "");

  useEffect(() => {
    fetch(`${process.env.REACT_APP_BACKEND_URL}/api/holidays/active`)
      .then((r) => r.json())
      .then((d) => { setHoliday(d.active || null); setCoverage(d.coverage || null); })
      .catch(() => {});
  }, []);

  // Track the OS color-scheme so auto mode can react live.
  useEffect(() => {
    const mq = media();
    const onChange = (e) => setSystemDark(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const theme = useMemo(() => {
    if (auto) return systemDark ? darkTheme : lightTheme;
    return manual;
  }, [auto, systemDark, darkTheme, lightTheme, manual]);

  // The holiday theme overrides the user's choice while its window is active,
  // unless they've turned holiday themes off or manually picked a theme during it.
  const holidayApplies = !!holiday && !holidayOff && dismissed !== holiday.id;
  const applied = holidayApplies ? holiday.id : theme;

  // Apply the resolved theme to the DOM.
  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = applied;
    root.classList.toggle("dark", themeMode(applied) === "dark");
    // Tint the browser/OS chrome (e.g. iPhone side strip) to the active theme's background.
    const bg = getComputedStyle(root).getPropertyValue("--background").trim();
    if (bg) {
      document.querySelectorAll('meta[name="theme-color"]').forEach((m) => {
        m.removeAttribute("media");
        m.setAttribute("content", `hsl(${bg})`);
      });
    }
  }, [applied]);

  const setHolidayOff = useCallback((value) => {
    const v = !!value;
    setHolidayOffState(v);
    localStorage.setItem("pg-holiday-off", String(v));
  }, []);

  // Pick a theme: updates its light/dark slot and the manual selection.
  const setTheme = useCallback((value) => {
    const id = normalizeTheme(value);
    if (!id) return;
    if (themeMode(id) === "dark") {
      setDark(id);
      localStorage.setItem("pg-theme-dark", id);
    } else {
      setLight(id);
      localStorage.setItem("pg-theme-light", id);
    }
    setManual(id);
    localStorage.setItem("pg-theme", id);
    // Manually choosing a theme during a holiday dismisses the auto-theme for it.
    if (holiday) {
      setDismissed(holiday.id);
      localStorage.setItem("pg-holiday-dismiss", holiday.id);
    }
  }, [holiday]);

  const setAuto = useCallback((value) => {
    const v = !!value;
    setAutoState(v);
    localStorage.setItem("pg-theme-auto", String(v));
  }, []);

  // Hydrate directly from a saved account preference set (no side effects).
  const hydrate = useCallback((p) => {
    if (!p) return;
    if (p.autoTheme !== undefined) setAuto(p.autoTheme);
    const l = normalizeTheme(p.lightTheme);
    if (l && themeMode(l) === "light") { setLight(l); localStorage.setItem("pg-theme-light", l); }
    const d = normalizeTheme(p.darkTheme);
    if (d && themeMode(d) === "dark") { setDark(d); localStorage.setItem("pg-theme-dark", d); }
    const m = normalizeTheme(p.theme);
    if (m) { setManual(m); localStorage.setItem("pg-theme", m); }
  }, [setAuto]);

  return (
    <ThemeContext.Provider
      value={{
        theme, appliedTheme: applied, auto, lightTheme, darkTheme, setTheme, setAuto, hydrate,
        holiday, holidayApplies, holidayOff, setHolidayOff, coverage,
      }}
    >
      {children}
    </ThemeContext.Provider>
  );
}
