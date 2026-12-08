import { createContext, useContext, useState, useEffect, useCallback, useRef } from "react";
import { toast } from "sonner";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { themeMode, SECRET_THEME_IDS, SEASON_THEME_IDS, THEME_MAP } from "@/lib/themes";
import { AVATAR_MAP } from "@/lib/avatars";
import { setSfxEnabled, initSfxUnlock, playSfx } from "@/lib/sfx";

const SettingsContext = createContext(null);

export const useSettings = () => useContext(SettingsContext);

const DEFAULTS = {
  reducedMotion: false,
  sound: true, // chiptune sound effects
  defaultMedia: "sprite", // "sprite" | "photo"
  defaultPrecision: "exact", // "exact" | "obscured"
  distanceUnit: "km", // "km" | "mi"
  tempUnit: "C", // "C" | "F"
  locationEnabled: true, // master gate for any location request
  autoSaveLivePhotos: false, // auto-download live-camera photos to the device
};

const KEYS = {
  reducedMotion: "pg-reduced-motion",
  sound: "pg-sound",
  defaultMedia: "pg-default-media",
  defaultPrecision: "pg-default-precision",
  distanceUnit: "pg-distance-unit",
  tempUnit: "pg-temp-unit",
  locationEnabled: "pg-location-enabled",
  autoSaveLivePhotos: "pg-autosave-live",
};

function coerce(key, raw) {
  if (raw == null) return undefined;
  if (key === "reducedMotion") return raw === "true";
  if (key === "sound") return raw === "true";
  if (key === "defaultMedia") return raw === "sprite" || raw === "photo" ? raw : undefined;
  if (key === "defaultPrecision") return raw === "exact" || raw === "obscured" ? raw : undefined;
  if (key === "distanceUnit") return raw === "km" || raw === "mi" ? raw : undefined;
  if (key === "tempUnit") return raw === "C" || raw === "F" ? raw : undefined;
  if (key === "locationEnabled") return raw === "true" || raw === "false" ? raw === "true" : undefined;
  if (key === "autoSaveLivePhotos") return raw === "true" || raw === "false" ? raw === "true" : undefined;
  return undefined;
}

function load() {
  const s = { ...DEFAULTS };
  try {
    for (const key of Object.keys(KEYS)) {
      const v = coerce(key, localStorage.getItem(KEYS[key]));
      if (v !== undefined) s[key] = v;
    }
  } catch {
    /* ignore */
  }
  return s;
}

function writeLocal(key, value) {
  try {
    localStorage.setItem(KEYS[key], String(value));
  } catch {
    /* ignore */
  }
}

export function SettingsProvider({ children }) {
  const [settings, setSettings] = useState(load);
  const [unlockedThemes, setUnlockedThemes] = useState([]);
  const [unlockedAvatars, setUnlockedAvatars] = useState([]);
  const { user } = useAuth();
  const { theme, auto, lightTheme, darkTheme, setTheme, setAuto, hydrate } = useTheme();
  const hydrated = useRef(false);
  const syncedThemes = useRef(false);

  // Reflect reduced-motion as a root class so CSS + the parallax handler can react.
  useEffect(() => {
    document.documentElement.classList.toggle("reduce-motion", settings.reducedMotion);
    if (settings.reducedMotion) {
      document.documentElement.style.setProperty("--bg-shift", "0px");
    }
  }, [settings.reducedMotion]);

  // Keep the SFX engine in sync with the sound setting; unlock audio once.
  useEffect(() => {
    initSfxUnlock();
  }, []);
  useEffect(() => {
    setSfxEnabled(settings.sound);
  }, [settings.sound]);

  // Subtle click SFX — restricted to primary/major action buttons only (opt-in
  // via the `sfx-click` class or a primary-tinted button), so the UI stays calm.
  useEffect(() => {
    const onClick = (e) => {
      const el = e.target.closest("button, [role='button']");
      if (!el || el.disabled || el.getAttribute("aria-disabled") === "true") return;
      const cls = el.className || "";
      const isPrimary =
        el.classList.contains("sfx-click") ||
        el.type === "submit" ||
        (typeof cls === "string" && cls.includes("bg-primary"));
      if (!isPrimary) return;
      playSfx("click");
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);

  // Hydrate from the account's saved preferences once per session (server wins).
  useEffect(() => {
    if (user === false) {
      hydrated.current = false;
      return;
    }
    if (!user || hydrated.current) return;
    hydrated.current = true;
    const p = user.preferences || {};
    setSettings((prev) => {
      const next = { ...prev };
      for (const key of Object.keys(KEYS)) {
        if (p[key] !== undefined) {
          next[key] = p[key];
          writeLocal(key, p[key]);
        }
      }
      return next;
    });
    hydrate(p);
  }, [user, hydrate]);

  const persistServer = useCallback(
    (partial) => {
      if (!user || user.is_guest) return; // demo settings apply locally only
      api.put("/settings", partial).catch(() => {
        /* best-effort; localStorage keeps the value */
      });
    },
    [user]
  );

  // (Re)evaluate Easter-egg avatar unlocks; toasts anything newly earned.
  const syncAvatars = useCallback(() => {
    if (!user || user.is_guest) return;
    api
      .post("/avatars/sync")
      .then(({ data }) => {
        setUnlockedAvatars(data.unlocked || []);
        (data.newly || []).forEach((id) => {
          const label = AVATAR_MAP[id]?.label || "Special avatar";
          toast.success(`Secret avatar unlocked: ${label}!`, {
            description: "Choose it in Edit profile → Special avatars.",
          });
        });
      })
      .catch(() => {});
  }, [user]);

  // Report an activity event and (re)evaluate secret-theme unlocks. Toasts any
  // newly unlocked theme. Guests never unlock; admins are all-unlocked server-side.
  const fireThemeEvent = useCallback(
    (event = "sync") => {
      if (!user || user.is_guest) return;
      api
        .post("/themes/event", { event })
        .then(({ data }) => {
          setUnlockedThemes(data.unlocked || []);
          (data.newly || []).forEach((id) => {
            const label = THEME_MAP[id]?.label || "Secret theme";
            toast.success(`Secret theme unlocked: ${label}!`, {
              description: "Find it in Settings → Appearance.",
            });
          });
        })
        .catch(() => {});
      // Any activity may also satisfy an avatar unlock — re-check.
      syncAvatars();
    },
    [user, syncAvatars]
  );

  // Sync unlocked themes once per session (also catches server-verifiable unlocks
  // like distance/places/collection that accrued while away).
  useEffect(() => {
    if (user === false) {
      syncedThemes.current = false;
      setUnlockedThemes([]);
      setUnlockedAvatars([]);
      return;
    }
    if (!user || user.is_guest || syncedThemes.current) return;
    syncedThemes.current = true;
    fireThemeEvent("sync");
  }, [user, fireThemeEvent]);

  const updateSetting = useCallback(
    (key, value) => {
      setSettings((prev) => ({ ...prev, [key]: value }));
      writeLocal(key, value);
      persistServer({ [key]: value });
    },
    [persistServer]
  );

  // Theme lives in ThemeContext; expose helpers that also sync to the account.
  const setThemeSynced = useCallback(
    (value) => {
      setTheme(value);
      const mode = value && themeMode(value);
      const partial = { theme: value };
      if (mode === "dark") partial.darkTheme = value;
      else if (mode === "light") partial.lightTheme = value;
      // Secret and seasonal/holiday themes are standalone (not part of Auto
      // light/dark pairing) — selecting one turns Auto (follow-system) off.
      if (SECRET_THEME_IDS.includes(value) || SEASON_THEME_IDS.includes(value)) {
        setAuto(false);
        partial.autoTheme = false;
      }
      persistServer(partial);
    },
    [setTheme, setAuto, persistServer]
  );

  const setAutoSynced = useCallback(
    (value) => {
      setAuto(value);
      persistServer({ autoTheme: !!value });
    },
    [setAuto, persistServer]
  );

  return (
    <SettingsContext.Provider
      value={{
        settings,
        updateSetting,
        theme,
        auto,
        lightTheme,
        darkTheme,
        setTheme: setThemeSynced,
        setAuto: setAutoSynced,
        unlockedThemes,
        unlockedAvatars,
        fireThemeEvent,
      }}
    >
      {children}
    </SettingsContext.Provider>
  );
}
