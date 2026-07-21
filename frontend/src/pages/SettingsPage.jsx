import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Settings as SettingsIcon, Sun, Moon, Zap, Image, Camera,
  MapPin, EyeOff, Ruler, Thermometer, Trash2, AlertTriangle, Loader2, Download,
  MonitorSmartphone, LocateFixed, Navigation,
  Bell, Heart, Gem, Milestone, Award, Target, Flame, Sparkles, KeyRound, PartyPopper, UserPlus,
  Volume2, VolumeX,
} from "lucide-react";
import { useSettings } from "@/context/SettingsContext";
import { setSfxEnabled, playSfx } from "@/lib/sfx";
import { useTheme } from "@/context/ThemeContext";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { Switch } from "@/components/ui/switch";
import ThemePicker from "@/components/ThemePicker";
import ManageMembership from "@/components/ManageMembership";
import PushToggle from "@/components/PushToggle";
import { themeMode, SEASON_THEME_IDS } from "@/lib/themes";
import api from "@/lib/api";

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
  { key: "reactions", Icon: Heart, title: "Reactions", desc: "When someone reacts to your rides or routes." },
  { key: "follows", Icon: UserPlus, title: "New followers", desc: "When someone starts following you." },
  { key: "spotlight", Icon: Gem, title: "Community spotlights", desc: "When your ride enters Rarest Finds or Most Loved." },
  { key: "leaderboard", Icon: Milestone, title: "Leaderboard standings", desc: "Your weekly rank on the quest leaderboard." },
  { key: "badges", Icon: Award, title: "Badge unlocks", desc: "When you earn a new badge." },
  { key: "quests", Icon: Target, title: "Daily quests", desc: "When you complete a daily quest." },
  { key: "streaks", Icon: Flame, title: "Streaks", desc: "Streak milestones and end-of-day reminders." },
  { key: "digest", Icon: Sparkles, title: "Weekly recap", desc: "A short summary of your week in PixelGarage." },
  { key: "pro", Icon: KeyRound, title: "Pro membership", desc: "Pro welcome, renewal and expiry reminders." },
];

export default function SettingsPage() {
  const { settings, updateSetting, theme, auto, lightTheme, darkTheme, setTheme, setAuto, unlockedThemes } = useSettings();
  const { holiday, holidayOff, setHolidayOff } = useTheme();
  const { setUser, user } = useAuth();
  const isFounder = !!user?.is_admin;
  const seasonalIds = isFounder ? SEASON_THEME_IDS : (holiday ? [holiday.id] : []);
  const confirm = useConfirm();
  const isGuest = user?.is_guest;
  const navigate = useNavigate();
  const [deleting, setDeleting] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [notifPrefs, setNotifPrefs] = useState(() => user?.preferences?.notifPrefs || {});

  const toggleNotif = (key, v) => {
    const next = { ...notifPrefs, [key]: v };
    setNotifPrefs(next);
    api.put("/settings", { notifPrefs: next })
      .then(() => setUser((u) => (u ? { ...u, preferences: { ...(u.preferences || {}), notifPrefs: next } } : u)))
      .catch(() => toast.error("Couldn't save that preference. Please try again."));
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      const res = await api.get("/account/export", { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `pixelgarage-export-${new Date().toISOString().slice(0, 10)}.zip`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success("Your data export (ZIP) has downloaded");
    } catch {
      toast.error("Couldn't export your data. Please try again.");
    } finally {
      setExporting(false);
    }
  };

  const handleDelete = async () => {
    const ok = await confirm({
      title: "Delete your account?",
      description:
        "This will immediately and permanently delete your account and all of your data — every scan, route, photo, and sprite. There's no going back.",
      confirmText: "Yes, delete everything",
      holdToConfirm: true,
      holdMs: 5000,
    });
    if (!ok) return;
    setDeleting(true);
    try {
      await api.delete("/account");
      setUser(false);
      toast.success("Your account and all data have been deleted");
      navigate("/login", { replace: true });
    } catch {
      toast.error("Couldn't delete your account. Please try again.");
      setDeleting(false);
    }
  };

  return (
    <div data-testid="settings-page" className="mx-auto max-w-3xl">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <SettingsIcon className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Settings
        </h1>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Tune PixelGarage to your taste. These preferences sync to your account and follow you across
        devices.
      </p>

      <div className="space-y-4">
        {!isGuest && (
          <>
            <p data-testid="settings-section-membership" className="px-1 pt-1 font-vt323 text-lg uppercase tracking-widest text-secondary">
              Membership
            </p>
            <ManageMembership />
          </>
        )}
        <p data-testid="settings-section-preferences" className="px-1 pt-4 font-vt323 text-lg uppercase tracking-widest text-secondary">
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

          <ThemePicker
            value={theme}
            onChange={setTheme}
            auto={auto}
            lightTheme={lightTheme}
            darkTheme={darkTheme}
            unlocked={unlockedThemes}
            seasonalIds={seasonalIds}
          />

          <div className="mt-4 flex items-center justify-between gap-3 rounded-xl border-2 border-border bg-muted/40 px-4 py-3 sm:pl-12">
            <div className="flex items-center gap-2">
              <PartyPopper className="h-4 w-4 text-primary" />
              <div>
                <p className="font-fredoka text-sm font-semibold text-foreground">Holiday themes</p>
                <p className="font-nunito text-xs text-muted-foreground">
                  Automatically dress up the app for holidays like Halloween, Diwali and Christmas.
                </p>
              </div>
            </div>
            <Switch
              data-testid="setting-holiday-themes"
              checked={!holidayOff}
              onCheckedChange={(v) => setHolidayOff(!v)}
            />
          </div>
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

        <Row Icon={settings.defaultMedia === "sprite" ? Image : Camera} title="Default card view" desc="Show the pixel sprite or the original photo first on vehicle cards.">
          <Segmented
            testid="setting-media"
            value={settings.defaultMedia}
            onChange={(v) => updateSetting("defaultMedia", v)}
            options={[
              { id: "sprite", label: "Sprite", Icon: Image },
              { id: "photo", label: "Photo", Icon: Camera },
            ]}
          />
        </Row>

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
                      ? "PixelGarage may ask for your location for the features above."
                      : "PixelGarage won't request your location anywhere."}
                  </p>
                </div>
              </div>
              <Switch
                data-testid="setting-location-enabled"
                checked={settings.locationEnabled}
                onCheckedChange={(v) => updateSetting("locationEnabled", v)}
              />
            </div>
            <div
              className={`flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between ${
                settings.locationEnabled ? "" : "pointer-events-none opacity-50"
              }`}
            >
              <span className="flex items-center gap-2 font-fredoka text-sm font-semibold text-foreground">
                {settings.defaultPrecision === "exact" ? <MapPin className="h-4 w-4 text-primary" /> : <EyeOff className="h-4 w-4 text-primary" />}
                Default scan location
              </span>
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
          </>
        )}

        {/* Data & Privacy */}
        <p data-testid="settings-section-data" className="px-1 pt-4 font-vt323 text-lg uppercase tracking-widest text-secondary">
          Data &amp; Privacy
        </p>
        {/* Data export */}
        <Row Icon={Download} title="Export my data" desc="Download a complete copy of your account as a ZIP — a data.json plus every scan photo and sprite as image files.">
          <button
            data-testid="export-data-btn"
            onClick={handleExport}
            disabled={exporting || isGuest}
            title={isGuest ? "Available after signing up" : undefined}
            className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2 disabled:pointer-events-none disabled:opacity-50"
          >
            {exporting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
            {exporting ? "Preparing…" : "Export ZIP"}
          </button>
        </Row>
        {isGuest && (
          <p data-testid="settings-guest-note" className="-mt-2 px-1 font-nunito text-xs text-muted-foreground">
            Exporting data and deleting your account are available once you create a free account.
          </p>
        )}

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
                  sprites. This cannot be undone.
                </p>
              </div>
            </div>
            <button
              data-testid="delete-account-btn"
              onClick={handleDelete}
              disabled={isGuest || deleting}
              title={isGuest ? "Available after signing up" : undefined}
              className="flex shrink-0 items-center justify-center gap-2 rounded-xl border-2 border-b-4 border-destructive bg-destructive px-4 py-2 font-fredoka text-sm font-semibold text-destructive-foreground transition-transform duration-150 hover:opacity-90 active:translate-y-1 active:border-b-2 disabled:pointer-events-none disabled:opacity-70"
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
