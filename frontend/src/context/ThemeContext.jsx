import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { normalizeTheme, themeMode } from "@/lib/themes";

const ThemeContext = createContext(null);

export const useTheme = () => useContext(ThemeContext);

function getInitialTheme() {
  const saved = normalizeTheme(localStorage.getItem("pg-theme"));
  return saved || "sunny"; // cozy "Sunny Day" by default
}

export function ThemeProvider({ children }) {
  const [theme, setThemeRaw] = useState(getInitialTheme);

  // Accept either a new theme id or a legacy "light"/"dark" value.
  const setTheme = useCallback((value) => {
    const next = normalizeTheme(value);
    if (next) setThemeRaw(next);
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    root.classList.toggle("dark", themeMode(theme) === "dark");
    localStorage.setItem("pg-theme", theme);
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}
