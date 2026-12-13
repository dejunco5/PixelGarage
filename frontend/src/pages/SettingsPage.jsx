import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import SpriteBillingNotice from "@/components/SpriteBillingNotice";
import { toast } from "sonner";
import {
  Settings as SettingsIcon, Sun, Moon, Zap, Image, Camera,
  MapPin, EyeOff, Ruler, Thermometer, Trash2, AlertTriangle, Loader2, Download,
  MonitorSmartphone, LocateFixed, Navigation, RotateCcw, Eraser,
  Heart, MessageCircle, Gem, Milestone, Award, Target, Flame, Sparkles, KeyRound, PartyPopper, UserPlus,
  Volume2, VolumeX, Globe, ChevronDown, Mail, Lock,
} from "lucide-react";
import { useSettings } from "@/context/SettingsContext";
import { setSfxEnabled, playSfx } from "@/lib/sfx";
import { useTheme } from "@/context/ThemeContext";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { Switch } from "@/components/ui/switch";
import ThemePicker from "@/components/ThemePicker";
import PushToggle from "@/components/PushToggle";
import PageHeader from "@/components/PageHeader";
import PasswordStrength, { passwordWeakReason } from "@/components/PasswordStrength";
import { themeMode, SEASON_THEME_IDS, THEME_MAP } from "@/lib/themes";
import DataExportButton from "@/components/DataExportButton";
import api, { formatApiError } from "@/lib/api";
import BlockedMembers from "@/components/BlockedMembers";

function Segmented({ value, onChange, options, testid }) {
  return (
    <div data-testid={testid} className="flex gap-2">
      {options.map((o) => {
        const active = value === o.id;
        const Icon = o.Icon;
        return (
          <button
            key={o.id}
            data-testid={`${testid}-${o.id}`}
            onClick={() => onChange(o.id)}
            className={`flex items-center gap-1.5 rounded-xl border-2 px-4 py-2 font-fredoka text-sm font-semibold transition-colors duration-150 ${
              active
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
            }`}
          >
            {Icon && <Icon className="h-4 w-4" />}
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

function Row({ Icon, title, desc, children }) {
  return (
    <div className="card-cozy flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Icon className="h-5 w-5" />
        </span>
        <div>
          <h3 className="font-fredoka text-base font-bold text-foreground">{title}</h3>
          <p className="max-w-md font-nunito text-sm text-muted-foreground">{desc}</p>
        </div>
      </div>
      <div className="shrink-0 sm:pl-4">{children}</div>
    </div>
  );
}

const NOTIF_CATEGORIES = [
  { key: "reactions", Icon: Heart, title: "Hearts", desc: "When someone hearts your rides or routes." },
  { key: "comments", Icon: MessageCircle, title: "Comments & mentions", desc: "New comments on your posts, and when someone @mentions you." },
  { key: "follows", Icon: UserPlus, title: "New followers", desc: "When someone starts following you." },
  { key: "spotlight", Icon: Gem, title: "Community spotlights", desc: "When your ride enters Rarest Finds or Most Loved." },
  { key: "leaderboard", Icon: Milestone, title: "Leaderboard standings", desc: "Your weekly rank on the quest leaderboard." },
  { key: "badges", Icon: Award, title: "Badge unlocks", desc: "When you earn a new badge." },
  { key: "quests", Icon: Target, title: "Daily quests", desc: "When you complete a daily quest." },
  { key: "streaks", Icon: Flame, title: "Streaks", desc: "Streak milestones and end-of-day reminders." },
  { key: "digest", Icon: Sparkles, title: "Weekly recap", desc: "A short summary of your week in Art Garage." },
  { key: "appUpdates", Icon: Sparkles, title: "App updates", desc: "When What's New has fresh features and fixes." },
];

export default function SettingsPage() {
  const { settings, updateSetting, theme, auto, lightTheme, darkTheme, setTheme, setAuto, unlockedThemes } = useSettings();
  const { holiday, holidayOff, setHolidayOff } = useTheme();
  const { setUser, user, logout } = useAuth();

  const IANA_ZONES = (() => {
    try {
      return Intl.supportedValuesOf("timeZone");
    } catch {
      return [];
    }
  })();
  const detectedTz = (() => {
    try {
      return Intl.DateTimeFormat().resolvedOptions().timeZone;
    } catch {
      return "";
    }
  })();
  const saveTimezone = async (tz, opts = {}) => {
    try {
      const { data } = await api.post("/profile/timezone", { timezone: tz, ...opts });
      setUser((p) => (p ? { ...p, timezone: data.timezone, timezone_manual: !!data.manual } : p));
      toast.success(opts.reset ? "Using your device's timezone." : "Timezone updated.");
    } catch {
      toast.error("Couldn't update timezone.");
    }
  };
  const seesAllSeasonalThemes = !!user?.is_admin;
  const seasonalIds = seesAllSeasonalThemes ? SEASON_THEME_IDS : (holiday ? [holiday.id] : []);
  const [themeOpen, setThemeOpen] = useState(false);
  const currentTheme = THEME_MAP[theme];
  const currentSwatch = currentTheme?.swatch;
  const currentLabel = currentTheme?.label || "Custom";
  const confirm = useConfirm();
  const isGuest = user?.is_guest;
  const navigate = useNavigate();
  const [deleting, setDeleting] = useState(false);
  const [resettingData, setResettingData] = useState(false);
  const [resettingProgress, setResettingProgress] = useState(false);
  const [startingFresh, setStartingFresh] = useState(false);
  const [notifPrefs, setNotifPrefs] = useState(() => user?.preferences?.notifPrefs || {});
  const [emailDigest, setEmailDigest] = useState(() => user?.preferences?.emailDigest || "off");
  const [showHome, setShowHome] = useState(() => !!user?.preferences?.showHomeOnProfile);
  const [profileVisibility, setProfileVisibility] = useState(() => user?.preferences?.profileVisibility || "public");

  const changeVisibility = (value) => {
    const prev = profileVisibility;
    setProfileVisibility(value);
    api.put("/settings", { profileVisibility: value })
      .then(() => setUser((u) => (u ? { ...u, preferences: { ...(u.preferences || {}), profileVisibility: value } } : u)))
      .catch(() => { setProfileVisibility(prev); toast.error("Couldn't save that preference. Please try again."); });
  };

  const changeShowHome = (value) => {
    setShowHome(value);
    api.put("/settings", { showHomeOnProfile: value })
      .then(() => setUser((u) => (u ? { ...u, preferences: { ...(u.preferences || {}), showHomeOnProfile: value } } : u)))
      .catch(() => { setShowHome((v) => !v); toast.error("Couldn't save that preference. Please try again."); });
  };
  const [sendingPreview, setSendingPreview] = useState(false);
  // Change-password form
  const [pwOpen, setPwOpen] = useState(false);
  const [cpCurrent, setCpCurrent] = useState("");
  const [cpNew, setCpNew] = useState("");
  const [cpConfirm, setCpConfirm] = useState("");
  const [cpBusy, setCpBusy] = useState(false);
  // Bring-your-own Gemini key form
  const [gkOpen, setGkOpen] = useState(false);
  const [gkValue, setGkValue] = useState("");
  const [gkBusy, setGkBusy] = useState(false);
  const [gkRemoving, setGkRemoving] = useState(false);

  const submitChangePassword = async (e) => {
    e.preventDefault();
    if (cpNew.length < 8) { toast.error("New password must be at least 8 characters."); return; }
    const weak = passwordWeakReason(cpNew, { email: user?.email, name: user?.name });
    if (weak) { toast.error(weak); return; }
    if (cpNew !== cpConfirm) { toast.error("New passwords don't match."); return; }
    setCpBusy(true);
    try {
      await api.post("/profile/change-password", { current_password: cpCurrent, new_password: cpNew });
      toast.success("Password updated. Other devices have been signed out.");
      setPwOpen(false);
      setCpCurrent(""); setCpNew(""); setCpConfirm("");
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail) || "Couldn't change your password.");
    } finally {
      setCpBusy(false);
    }
  };

  // Deep link from the Scan page (/settings#ai-key): jump to the key form.
  useEffect(() => {
    if (window.location.hash !== "#ai-key" || isGuest) return;
    if (!user?.has_gemini_key) setGkOpen(true);
    const t = setTimeout(() => document.getElementById("ai-key")?.scrollIntoView({ behavior: "smooth" }), 300);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isGuest]);

  const submitGeminiKey = async (e) => {
    e.preventDefault();
    if (!gkValue.trim()) return;
    setGkBusy(true);
    try {
      await api.post("/profile/gemini-key", { api_key: gkValue.trim() });
      toast.success("Gemini key saved — you can scan now!");
      setUser((u) => (u ? { ...u, has_gemini_key: true, scan_limit: null } : u));
      setGkOpen(false);
      setGkValue("");
    } catch (err) {
      toast.error(formatApiError(err.response?.data?.detail) || "Couldn't save that key.");
    } finally {
      setGkBusy(false);
    }
  };

  const removeGeminiKey = async () => {
    const ok = await confirm({
      title: "Remove your Gemini key?",
      description: "You won't be able to scan vehicles or get AI write-ups until you add a key again.",
      confirmText: "Remove key",
      destructive: true,
    });
    if (!ok) return;
    setGkRemoving(true);
    try {
      await api.delete("/profile/gemini-key");
      toast.success("Gemini key removed.");
      setUser((u) => (u ? { ...u, has_gemini_key: false, scan_limit: 0 } : u));
    } catch {
      toast.error("Couldn't remove that key. Please try again.");
    } finally {
      setGkRemoving(false);
    }
  };

  const changeDigest = (value) => {
    setEmailDigest(value);
    api.put("/settings", { emailDigest: value })
      .then(() => setUser((u) => (u ? { ...u, preferences: { ...(u.preferences || {}), emailDigest: value } } : u)))
      .catch(() => toast.error("Couldn't save that preference. Please try again."));
  };

  const sendTestDigest = async () => {
    setSendingPreview(true);
    try {
      const { data } = await api.post("/profile/digest-preview");
      if (data?.sent) toast.success(`Sent a sample digest to ${data.email}`);
      else toast.error("Couldn't send the preview right now. Please try again shortly.");
    } catch {
      toast.error("Couldn't send the preview right now. Please try again shortly.");
    } finally {
      setSendingPreview(false);
    }
  };

  const toggleNotif = (key, v) => {
    const next = { ...notifPrefs, [key]: v };
    setNotifPrefs(next);
    api.put("/settings", { notifPrefs: next })
      .then(() => setUser((u) => (u ? { ...u, preferences: { ...(u.preferences || {}), notifPrefs: next } } : u)))
      .catch(() => toast.error("Couldn't save that preference. Please try again."));
  };


  const handleResetData = async () => {
    const ok = await confirm({
      title: "Delete all your content?",
      description:
        "This permanently deletes ALL of your vehicles, routes and events — including their photos, artworks, check-ins and reactions. Your account, badges and progress are kept. This cannot be undone.",
      confirmText: "Delete all content",
      holdToConfirm: true,
      holdMs: 5000,
    });
    if (!ok) return;
    setResettingData(true);
    try {
      const { data } = await api.post("/account/reset-data");
      const d = data.deleted || {};
      toast.success(`Deleted ${d.vehicles || 0} vehicles, ${d.routes || 0} routes, ${d.events || 0} events`);
    } catch {
      toast.error("Couldn't delete your content. Please try again.");
    } finally {
      setResettingData(false);
    }
  };

  const handleResetProgress = async () => {
    const ok = await confirm({
      title: "Reset your progress?",
      description:
        "This erases your unlocked badges, level & XP, daily-quest streaks and completions, hunts and other earned progress. Your vehicles, routes and events are kept. This cannot be undone.",
      confirmText: "Reset progress",
      holdToConfirm: true,
      holdMs: 5000,
    });
    if (!ok) return;
    setResettingProgress(true);
    try {
      await api.post("/account/reset-progress");
      setUser((u) =>
        u
          ? {
              ...u,
              earned_badges: [],
              xp: 0,
              total_quests_completed: 0,
              quest_streak: { count: 0, last_date: null },
              quest_streak_best: 0,
              hunts_completed: 0,
              spotlight_hits: 0,
            }
          : u
      );
      toast.success("Your progress has been reset");
    } catch {
      toast.error("Couldn't reset your progress. Please try again.");
    } finally {
      setResettingProgress(false);
    }
  };

  const handleStartFresh = async () => {
    const ok = await confirm({
      title: "Start fresh?",
      description:
        "This wipes EVERYTHING for a brand-new experience: deletes all your vehicles, routes and events, AND resets your badges, level, streaks and progress. You'll be taken back to the welcome flow. Your account stays. This cannot be undone.",
      confirmText: "Start fresh",
      destructive: true,
      holdToConfirm: true,
      holdMs: 6000,
    });
    if (!ok) return;
    setStartingFresh(true);
    try {
      await api.post("/account/start-fresh");
      setUser((u) =>
        u
          ? {
              ...u,
              onboarded: false,
              earned_badges: [],
              xp: 0,
              total_quests_completed: 0,
              quest_streak: { count: 0, last_date: null },
              quest_streak_best: 0,
              hunts_completed: 0,
              spotlight_hits: 0,
            }
          : u
      );
      toast.success("Fresh start ready — welcome back!");
      navigate("/home");
    } catch {
      toast.error("Couldn't start fresh. Please try again.");
    } finally {
      setStartingFresh(false);
    }
  };

  const handleDelete = async () => {
    const ok = await confirm({
      title: "Delete your account?",
      description:
        "This will immediately and permanently delete your account and all of your data — every spot, route, photo, and artwork. There's no going back.",
      confirmText: "Yes, delete everything",
      holdToConfirm: true,
      holdMs: 5000,
    });
    if (!ok) return;
    setDeleting(true);
    try {
      await api.delete("/account");
      toast.success("Your account and all data have been deleted");
      await logout();
      navigate("/home", { replace: true });
    } catch {
      toast.error("Couldn't delete your account. Please try again.");
      setDeleting(false);
    }
  };

  return (
    <div data-testid="settings-page" className="mx-auto max-w-3xl">
      <PageHeader
        icon={SettingsIcon}
        title="Settings"
        subtitle="Tune Art Garage to your taste — your preferences sync across devices."
        testid="settings-header"
      />

      <div className="space-y-4">
        <p data-testid="settings-section-preferences" className="px-1 pt-1 font-vt323 text-lg uppercase tracking-widest text-secondary">
          Preferences
        </p>
        {/* Appearance / theme picker */}
        <div className="card-cozy p-5">
          <div className="mb-4 flex items-start gap-3">
            <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
              {themeMode(theme) === "dark" ? <Moon className="h-5 w-5" /> : <Sun className="h-5 w-5" />}
            </span>
            <div>
              <h3 className="font-fredoka text-base font-bold text-foreground">Appearance</h3>
              <p className="max-w-md font-nunito text-sm text-muted-foreground">
                Pick a theme — five cozy light palettes and five moody dark ones. Applies instantly.
              </p>
            </div>
          </div>

          {/* Follow system toggle */}
          <div className="mb-4 flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted/40 px-4 py-3 sm:pl-12">
            <div className="flex items-center gap-2">
              <MonitorSmartphone className="h-4 w-4 text-primary" />
              <div>
                <p className="font-fredoka text-sm font-semibold text-foreground">Follow system</p>
                <p className="font-nunito text-xs text-muted-foreground">
                  {auto
                    ? "Auto-switches between your light and dark picks with your device."
                    : "Match your device's light or dark appearance automatically."}
                </p>
              </div>
            </div>
            <Switch
              data-testid="setting-auto-theme"
              checked={auto}
              onCheckedChange={setAuto}
            />
          </div>

          {/* Collapsible theme picker with a compact summary row (Option B) */}
          <button
            type="button"
            data-testid="theme-picker-toggle"
            aria-expanded={themeOpen}
            onClick={() => setThemeOpen((o) => !o)}
            className="mb-4 flex w-full items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted/40 px-4 py-3 transition-colors hover:bg-muted sm:pl-12"
          >
            <div className="flex min-w-0 items-center gap-3">
              {currentSwatch && (
                <span
                  className="flex h-8 w-9 shrink-0 items-center justify-center gap-1 overflow-hidden rounded-lg border border-border/60"
                  style={{ background: currentSwatch.bg }}
                >
                  <span className="h-3.5 w-3.5 rounded-full shadow-sm" style={{ background: currentSwatch.primary }} />
                  <span className="h-2 w-2 rounded-full shadow-sm" style={{ background: currentSwatch.accent }} />
                </span>
              )}
              <div className="min-w-0 text-left">
                <p className="font-fredoka text-sm font-semibold text-foreground">Theme</p>
                <p data-testid="theme-current-label" className="truncate font-nunito text-xs text-muted-foreground">
                  {currentLabel}{auto ? " · Auto" : ""}
                </p>
              </div>
            </div>
            <span className="flex shrink-0 items-center gap-1.5 font-fredoka text-xs font-semibold text-primary">
              {themeOpen ? "Done" : "Choose theme"}
              <ChevronDown className={`h-4 w-4 transition-transform duration-200 ${themeOpen ? "rotate-180" : ""}`} />
            </span>
          </button>

          {themeOpen && (
            <ThemePicker
              value={theme}
              onChange={setTheme}
              auto={auto}
              lightTheme={lightTheme}
              darkTheme={darkTheme}
              unlocked={unlockedThemes}
              seasonalIds={seasonalIds}
            />
          )}

          {holiday && (
            <div className="mt-4 flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted/40 px-4 py-3 sm:pl-12">
              <div className="flex items-center gap-2">
                <PartyPopper className="h-4 w-4 text-primary" />
                <div>
                  <p className="font-fredoka text-sm font-semibold text-foreground">Holiday theme</p>
                  <p className="font-nunito text-xs text-muted-foreground">
                    A seasonal theme is dressing up the app right now. Turn this off to use your own theme instead.
                  </p>
                </div>
              </div>
              <Switch
                data-testid="setting-holiday-themes"
                checked={!holidayOff}
                onCheckedChange={(v) => setHolidayOff(!v)}
              />
            </div>
          )}
        </div>

        <Row Icon={Zap} title="Reduced motion" desc="Turn off the background parallax drift and minimize animations.">
          <Switch
            data-testid="setting-reduced-motion"
            checked={settings.reducedMotion}
            onCheckedChange={(v) => updateSetting("reducedMotion", v)}
          />
        </Row>

        <Row Icon={settings.sound ? Volume2 : VolumeX} title="Sound effects" desc="Cozy 8-bit blips on scans, collects, level-ups and taps.">
          <Switch
            data-testid="setting-sound"
            checked={settings.sound}
            onCheckedChange={(v) => {
              updateSetting("sound", v);
              if (v) {
                setSfxEnabled(true);
                playSfx("toggle");
              }
            }}
          />
        </Row>

        <Row Icon={settings.defaultMedia === "sprite" ? Image : Camera} title="Default card view" desc="Show the artwork or the original photo first on vehicle cards.">
          <Segmented
            testid="setting-media"
            value={settings.defaultMedia}
            onChange={(v) => updateSetting("defaultMedia", v)}
            options={[
              { id: "sprite", label: "Artwork", Icon: Image },
              { id: "photo", label: "Photo", Icon: Camera },
            ]}
          />
        </Row>

        <Row Icon={Download} title="Auto-save live photos" desc="Automatically download each photo you take with the live camera to this device.">
          <Switch
            data-testid="setting-autosave-live"
            checked={settings.autoSaveLivePhotos}
            onCheckedChange={(v) => updateSetting("autoSaveLivePhotos", v)}
          />
        </Row>

        {user && !user.is_guest && (
          <Row
            Icon={Globe}
            title="Timezone"
            desc={
              user.timezone_manual
                ? "Set manually. Controls when your daily quests and streak reset."
                : "Auto-detected from your device's clock (not GPS). Controls when your daily quests and streak reset."
            }
          >
            <div className="flex flex-col items-stretch gap-2 sm:items-end">
              <select
                data-testid="setting-timezone"
                value={user.timezone || detectedTz}
                onChange={(e) => saveTimezone(e.target.value, { manual: true })}
                className="rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-sm text-foreground"
              >
                {(IANA_ZONES.length ? IANA_ZONES : [user.timezone || detectedTz].filter(Boolean)).map((z) => (
                  <option key={z} value={z}>
                    {z}
                  </option>
                ))}
              </select>
              {user.timezone_manual && detectedTz && (
                <button
                  data-testid="setting-timezone-auto"
                  onClick={() => saveTimezone(detectedTz, { reset: true })}
                  className="inline-flex items-center gap-1.5 self-end rounded-lg px-2 py-1 font-fredoka text-xs font-semibold text-primary hover:underline"
                >
                  <RotateCcw className="h-3.5 w-3.5" /> Use device timezone ({detectedTz})
                </button>
              )}
            </div>
          </Row>
        )}

        {/* Location */}
        <div className="card-cozy p-5">
          <div className="mb-4 flex items-start gap-3">
            <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <LocateFixed className="h-5 w-5" />
            </span>
            <div>
              <h3 className="font-fredoka text-base font-bold text-foreground">Location</h3>
              <p className="max-w-md font-nunito text-sm text-muted-foreground">
                Used for <b>Near me</b> on the map, geotagging your scans, and recording routes. Your
                browser's own location prompt is separate — it controls the actual permission.
              </p>
            </div>
          </div>
          <div className="space-y-4 sm:pl-12">
            <div className="flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted/40 px-4 py-3">
              <div className="flex items-center gap-2">
                <Navigation className="h-4 w-4 text-primary" />
                <div>
                  <p className="font-fredoka text-sm font-semibold text-foreground">Enable location features</p>
                  <p className="font-nunito text-xs text-muted-foreground">
                    {settings.locationEnabled
                      ? "Art Garage may ask for your location for the features above."
                      : "Art Garage won't request your location anywhere."}
                  </p>
                </div>
              </div>
              <Switch
                data-testid="setting-location-enabled"
                checked={settings.locationEnabled}
                onCheckedChange={(v) => updateSetting("locationEnabled", v)}
              />
            </div>
          </div>
        </div>

        {/* Combined units card */}
        <div className="card-cozy p-5">
          <div className="mb-4 flex items-start gap-3">
            <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <Ruler className="h-5 w-5" />
            </span>
            <div>
              <h3 className="font-fredoka text-base font-bold text-foreground">Units</h3>
              <p className="max-w-md font-nunito text-sm text-muted-foreground">
                Distance and temperature units used across routes and weather.
              </p>
            </div>
          </div>
          <div className="space-y-4 sm:pl-12">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <span className="flex items-center gap-2 font-fredoka text-sm font-semibold text-foreground">
                <Ruler className="h-4 w-4 text-primary" /> Distance
              </span>
              <Segmented
                testid="setting-units"
                value={settings.distanceUnit}
                onChange={(v) => updateSetting("distanceUnit", v)}
                options={[
                  { id: "km", label: "Kilometers" },
                  { id: "mi", label: "Miles" },
                ]}
              />
            </div>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <span className="flex items-center gap-2 font-fredoka text-sm font-semibold text-foreground">
                <Thermometer className="h-4 w-4 text-primary" /> Temperature
              </span>
              <Segmented
                testid="setting-temp"
                value={settings.tempUnit}
                onChange={(v) => updateSetting("tempUnit", v)}
                options={[
                  { id: "C", label: "Celsius" },
                  { id: "F", label: "Fahrenheit" },
                ]}
              />
            </div>
          </div>
        </div>

        {/* Notifications */}
        {!isGuest && (
          <>
            <p data-testid="settings-section-notifications" className="px-1 pt-4 font-vt323 text-lg uppercase tracking-widest text-secondary">
              Notifications
            </p>
            <p className="-mt-2 px-1 font-nunito text-xs text-muted-foreground">
              Choose which alerts land in your notification center. These sync to your account.
            </p>
            <PushToggle />
            {NOTIF_CATEGORIES.map((c) => (
              <Row key={c.key} Icon={c.Icon} title={c.title} desc={c.desc}>
                <Switch
                  data-testid={`setting-notif-${c.key}`}
                  checked={notifPrefs[c.key] !== false}
                  onCheckedChange={(v) => toggleNotif(c.key, v)}
                />
              </Row>
            ))}
            <BlockedMembers />
            <Row Icon={Mail} title="Email digest" desc="Get a summary of your unread notifications by email — daily (evening) or weekly (Sunday evening), in your local time.">
              <div data-testid="setting-email-digest" className="flex overflow-hidden rounded-xl border-2 border-border">
                {[
                  ["off", "Off"],
                  ["daily", "Daily"],
                  ["weekly", "Weekly"],
                ].map(([val, label]) => (
                  <button
                    key={val}
                    data-testid={`email-digest-${val}`}
                    onClick={() => changeDigest(val)}
                    className={`px-4 py-2 font-fredoka text-sm font-semibold transition-colors ${
                      emailDigest === val
                        ? "bg-primary text-primary-foreground"
                        : "bg-card text-muted-foreground hover:bg-muted"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </Row>
            <div className="px-1 pb-1">
              <button
                data-testid="send-test-digest"
                onClick={sendTestDigest}
                disabled={sendingPreview}
                className="font-nunito text-sm font-semibold text-primary transition-opacity hover:opacity-80 disabled:opacity-50"
              >
                {sendingPreview ? "Sending…" : "Send me a test digest now"}
              </button>
            </div>
          </>
        )}

        {/* Account security — password change (email accounts only) */}
        {!isGuest && user?.auth_provider === "email" && (
          <>
            <p data-testid="settings-section-security" className="px-1 pt-4 font-vt323 text-lg uppercase tracking-widest text-secondary">
              Account Security
            </p>
            <Row Icon={KeyRound} title="Change password" desc="Update your password. This signs you out of all other devices.">
              {!pwOpen && (
                <button
                  data-testid="change-password-btn"
                  onClick={() => setPwOpen(true)}
                  className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
                >
                  Change
                </button>
              )}
            </Row>
            {pwOpen && (
              <form data-testid="change-password-form" onSubmit={submitChangePassword} className="card-cozy -mt-2 flex flex-col gap-3 p-5">
                <input
                  data-testid="cp-current"
                  type="password"
                  autoComplete="current-password"
                  className="input-cozy"
                  placeholder="Current password"
                  value={cpCurrent}
                  onChange={(e) => setCpCurrent(e.target.value)}
                  required
                />
                <input
                  data-testid="cp-new"
                  type="password"
                  autoComplete="new-password"
                  className="input-cozy"
                  placeholder="New password (min 8 characters)"
                  value={cpNew}
                  onChange={(e) => setCpNew(e.target.value)}
                  required
                />
                <PasswordStrength password={cpNew} email={user?.email} name={user?.name} />
                <input
                  data-testid="cp-confirm"
                  type="password"
                  autoComplete="new-password"
                  className="input-cozy"
                  placeholder="Confirm new password"
                  value={cpConfirm}
                  onChange={(e) => setCpConfirm(e.target.value)}
                  required
                />
                <div className="flex gap-2">
                  <button
                    data-testid="cp-submit"
                    type="submit"
                    disabled={cpBusy}
                    className="btn-primary-cozy flex items-center justify-center gap-2 px-5 py-2.5 text-sm disabled:opacity-60"
                  >
                    {cpBusy && <Loader2 className="h-4 w-4 animate-spin" />}
                    Update password
                  </button>
                  <button
                    data-testid="cp-cancel"
                    type="button"
                    onClick={() => { setPwOpen(false); setCpCurrent(""); setCpNew(""); setCpConfirm(""); }}
                    className="rounded-xl px-4 py-2.5 font-fredoka text-sm font-semibold text-muted-foreground transition-colors hover:text-foreground"
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </>
        )}

        {/* Bring your own Gemini key — available to any signed-in (non-guest) account */}
        {!isGuest && (
          <>
            <p id="ai-key" data-testid="settings-section-gemini-key" className="scroll-mt-24 px-1 pt-4 font-vt323 text-lg uppercase tracking-widest text-secondary">
              AI &amp; API
            </p>
            <Row
              Icon={KeyRound}
              title="Bring your own Gemini key"
              desc={
                user?.has_gemini_key
                  ? "Key is set — unlimited scans on your own key. Never shown again after saving."
                  : "Scanning uses your own Google Gemini API key (free to create). Artworks need billing on it."
              }
            >
              {!gkOpen && (
                user?.has_gemini_key ? (
                  <div className="flex shrink-0 gap-2">
                  <button
                    data-testid="gemini-key-replace-btn"
                    onClick={() => setGkOpen(true)}
                    className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
                  >
                    Replace
                  </button>
                  <button
                    data-testid="gemini-key-remove-btn"
                    onClick={removeGeminiKey}
                    disabled={gkRemoving}
                    className="btn-danger-cozy flex shrink-0 items-center justify-center gap-2 px-4 py-2 text-sm disabled:opacity-60"
                  >
                    {gkRemoving && <Loader2 className="h-4 w-4 animate-spin" />}
                    Remove
                  </button>
                  </div>
                ) : (
                  <button
                    data-testid="gemini-key-add-btn"
                    onClick={() => setGkOpen(true)}
                    className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
                  >
                    Add
                  </button>
                )
              )}
            </Row>
            {user?.has_gemini_key && user?.sprites_need_billing && !gkOpen && (
              <div className="-mt-2"><SpriteBillingNotice compact testid="settings-sprite-billing" /></div>
            )}
            {gkOpen && (
              <form data-testid="gemini-key-form" onSubmit={submitGeminiKey} className="card-cozy -mt-2 flex flex-col gap-3 p-5">
                <input
                  data-testid="gemini-key-input"
                  type="password"
                  autoComplete="off"
                  className="input-cozy"
                  placeholder="Your Gemini API key"
                  value={gkValue}
                  onChange={(e) => setGkValue(e.target.value)}
                  required
                />
                <p className="font-nunito text-xs text-muted-foreground">
                  Get a key from{" "}
                  <a href="https://aistudio.google.com/api-keys" target="_blank" rel="noopener noreferrer" className="underline underline-offset-2 hover:text-foreground">
                    Google AI Studio
                  </a>
                  {" "}(<Link data-testid="gemini-key-guide-link" to="/guide/gemini-key" className="underline underline-offset-2 hover:text-foreground">step-by-step guide</Link>). We verify it works before saving.
                </p>
                <div className="flex gap-2">
                  <button
                    data-testid="gemini-key-submit"
                    type="submit"
                    disabled={gkBusy}
                    className="btn-primary-cozy flex items-center justify-center gap-2 px-5 py-2.5 text-sm disabled:opacity-60"
                  >
                    {gkBusy && <Loader2 className="h-4 w-4 animate-spin" />}
                    Save key
                  </button>
                  <button
                    data-testid="gemini-key-cancel"
                    type="button"
                    onClick={() => { setGkOpen(false); setGkValue(""); }}
                    className="rounded-xl px-4 py-2.5 font-fredoka text-sm font-semibold text-muted-foreground transition-colors hover:text-foreground"
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </>
        )}

        {/* Privacy */}
        {!isGuest && (
          <>
            <p data-testid="settings-section-privacy" className="px-1 pt-4 font-vt323 text-lg uppercase tracking-widest text-secondary">
              Privacy
            </p>
            <Row Icon={profileVisibility === "private" ? Lock : Globe} title="Profile visibility" desc="Public: anyone can view your profile page. Private: only you (and admins) can, and your public vehicles and routes are treated as Private — hidden from the Community, map and leaderboards, but share links still work and people who follow you still see your vehicles.">
              <Segmented
                testid="setting-profile-visibility"
                value={profileVisibility}
                onChange={changeVisibility}
                options={[
                  { id: "public", label: "Public", Icon: Globe },
                  { id: "private", label: "Private", Icon: Lock },
                ]}
              />
            </Row>
            <Row Icon={MapPin} title="Show home area on public profile" desc="When on, your saved home area name appears on your public profile. Your exact location is never shared.">
              <Switch
                data-testid="setting-show-home"
                checked={showHome}
                onCheckedChange={changeShowHome}
              />
            </Row>
            <Row Icon={settings.defaultPrecision === "exact" ? MapPin : EyeOff} title="Default location accuracy" desc="How new spots are geotagged — Exact, or Approximate to obscure your precise location. Requires location features (above) to be on.">
              <div className={settings.locationEnabled ? "" : "pointer-events-none opacity-50"}>
                <Segmented
                  testid="setting-precision"
                  value={settings.defaultPrecision}
                  onChange={(v) => updateSetting("defaultPrecision", v)}
                  options={[
                    { id: "exact", label: "Exact", Icon: MapPin },
                    { id: "obscured", label: "Approx.", Icon: EyeOff },
                  ]}
                />
              </div>
            </Row>
          </>
        )}

        {/* Data */}
        <p data-testid="settings-section-data" className="px-1 pt-4 font-vt323 text-lg uppercase tracking-widest text-secondary">
          Your Data
        </p>
        {/* Data export */}
        <Row Icon={Download} title="Export my data" desc="Get a complete copy of your account as a ZIP: a data.json plus every photo and artwork as image files. Prepared in the background, once a day.">
          <DataExportButton disabled={isGuest} />
        </Row>
        {isGuest && (
          <p data-testid="settings-guest-note" className="-mt-2 px-1 font-nunito text-xs text-muted-foreground">
            Exporting data and deleting your account are available once you create a free account.
          </p>
        )}

        {/* Reset options — keep the account, wipe content and/or progress */}
        <div className={`card-cozy border-secondary/40 p-5 ${isGuest ? "opacity-50" : ""}`}>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-secondary/15 text-secondary">
                <Eraser className="h-5 w-5" />
              </span>
              <div>
                <h3 className="font-fredoka text-base font-bold text-foreground">Delete all my content</h3>
                <p className="max-w-md font-nunito text-sm text-muted-foreground">
                  Remove every vehicle, route and event you've created (plus their photos, artworks,
                  check-ins and reactions). Your account, badges and progress stay.
                </p>
              </div>
            </div>
            <button
              data-testid="reset-data-btn"
              onClick={handleResetData}
              disabled={isGuest || resettingData}
              title={isGuest ? "Available after signing up" : undefined}
              className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-secondary bg-secondary px-4 py-2 font-fredoka text-sm font-semibold text-secondary-foreground transition-transform duration-150 hover:opacity-90 active:translate-y-1 active:border-b-2 disabled:pointer-events-none disabled:opacity-70"
            >
              {resettingData ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
              {resettingData ? "Deleting…" : "Delete content"}
            </button>
          </div>
          <div className="mt-4 flex flex-col gap-3 border-t-2 border-dashed border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-secondary/15 text-secondary">
                <RotateCcw className="h-5 w-5" />
              </span>
              <div>
                <h3 className="font-fredoka text-base font-bold text-foreground">Reset my progress</h3>
                <p className="max-w-md font-nunito text-sm text-muted-foreground">
                  Erase unlocked badges, level & XP, quest streaks and completions for a fresh start.
                  Your vehicles, routes and events are kept — badges tied to content you keep may re-earn as you use the app.
                </p>
              </div>
            </div>
            <button
              data-testid="reset-progress-btn"
              onClick={handleResetProgress}
              disabled={isGuest || resettingProgress}
              title={isGuest ? "Available after signing up" : undefined}
              className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-secondary bg-secondary px-4 py-2 font-fredoka text-sm font-semibold text-secondary-foreground transition-transform duration-150 hover:opacity-90 active:translate-y-1 active:border-b-2 disabled:pointer-events-none disabled:opacity-70"
            >
              {resettingProgress ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />}
              {resettingProgress ? "Resetting…" : "Reset progress"}
            </button>
          </div>
          <div className="mt-4 flex flex-col gap-3 border-t-2 border-dashed border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-secondary/15 text-secondary">
                <Sparkles className="h-5 w-5" />
              </span>
              <div>
                <h3 className="font-fredoka text-base font-bold text-foreground">Start fresh</h3>
                <p className="max-w-md font-nunito text-sm text-muted-foreground">
                  A brand-new experience in one step — deletes all your content AND resets your progress,
                  then drops you back on the welcome flow. Your account stays.
                </p>
              </div>
            </div>
            <button
              data-testid="start-fresh-btn"
              onClick={handleStartFresh}
              disabled={isGuest || startingFresh}
              title={isGuest ? "Available after signing up" : undefined}
              className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-secondary bg-secondary px-4 py-2 font-fredoka text-sm font-semibold text-secondary-foreground transition-transform duration-150 hover:opacity-90 active:translate-y-1 active:border-b-2 disabled:pointer-events-none disabled:opacity-70"
            >
              {startingFresh ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {startingFresh ? "Starting…" : "Start fresh"}
            </button>
          </div>
        </div>

        {/* Danger zone */}
        <div className={`card-cozy border-destructive/40 p-5 ${isGuest ? "opacity-50" : ""}`}>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-destructive/15 text-destructive">
                <AlertTriangle className="h-5 w-5" />
              </span>
              <div>
                <h3 className="font-fredoka text-base font-bold text-foreground">Delete account</h3>
                <p className="max-w-md font-nunito text-sm text-muted-foreground">
                  Permanently erase your account and everything in it — scans, routes, photos, and
                  artworks. This cannot be undone.
                </p>
              </div>
            </div>
            <button
              data-testid="delete-account-btn"
              onClick={handleDelete}
              disabled={isGuest || deleting}
              title={isGuest ? "Available after signing up" : undefined}
              className="btn-danger-cozy flex shrink-0 items-center justify-center gap-2 px-4 py-2 text-sm disabled:pointer-events-none disabled:opacity-70"
            >
              {deleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
              {deleting ? "Deleting…" : "Delete account"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
