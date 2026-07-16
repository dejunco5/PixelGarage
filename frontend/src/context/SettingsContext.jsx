import { createContext, useContext, useState, useEffect, useCallback } from "react";

const SettingsContext = createContext(null);

export const useSettings = () => useContext(SettingsContext);

const DEFAULTS = {
  reducedMotion: false,
  defaultMedia: "sprite", // "sprite" | "photo"
  defaultPrecision: "exact", // "exact" | "obscured"
  distanceUnit: "km", // "km" | "mi"
};

const KEYS = {
  reducedMotion: "pg-reduced-motion",
  defaultMedia: "pg-default-media",
  defaultPrecision: "pg-default-precision",
  distanceUnit: "pg-distance-unit",
};

function load() {
  const s = { ...DEFAULTS };
  try {
    const rm = localStorage.getItem(KEYS.reducedMotion);
    if (rm != null) s.reducedMotion = rm === "true";
    const dm = localStorage.getItem(KEYS.defaultMedia);
    if (dm === "sprite" || dm === "photo") s.defaultMedia = dm;
    const dp = localStorage.getItem(KEYS.defaultPrecision);
    if (dp === "exact" || dp === "obscured") s.defaultPrecision = dp;
    const du = localStorage.getItem(KEYS.distanceUnit);
    if (du === "km" || du === "mi") s.distanceUnit = du;
  } catch {
    /* ignore */
  }
  return s;
}

export function SettingsProvider({ children }) {
  const [settings, setSettings] = useState(load);

  // Reflect reduced-motion as a root class so CSS + the parallax handler can react.
  useEffect(() => {
    document.documentElement.classList.toggle("reduce-motion", settings.reducedMotion);
    // Immediately neutralize the parallax offset (don't wait for the next scroll).
    if (settings.reducedMotion) {
      document.documentElement.style.setProperty("--bg-shift", "0px");
    }
  }, [settings.reducedMotion]);

  const updateSetting = useCallback((key, value) => {
    setSettings((prev) => {
      const next = { ...prev, [key]: value };
      try {
        localStorage.setItem(KEYS[key], String(value));
      } catch {
        /* ignore */
      }
      return next;
    });
  }, []);

  return (
    <SettingsContext.Provider value={{ settings, updateSetting }}>
      {children}
    </SettingsContext.Provider>
  );
}
