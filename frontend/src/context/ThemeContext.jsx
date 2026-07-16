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

  // Apply the resolved theme to the DOM.
  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    root.classList.toggle("dark", themeMode(theme) === "dark");
  }, [theme]);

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
  }, []);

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
      value={{ theme, auto, lightTheme, darkTheme, setTheme, setAuto, hydrate }}
    >
      {children}
    </ThemeContext.Provider>
  );
}
