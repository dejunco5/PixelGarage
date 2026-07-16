import { Settings as SettingsIcon, Sun, Moon, Zap, Image, Camera, MapPin, EyeOff, Ruler } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useSettings } from "@/context/SettingsContext";
import { Switch } from "@/components/ui/switch";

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

export default function SettingsPage() {
  const { theme, toggleTheme } = useTheme();
  const { settings, updateSetting } = useSettings();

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
        Tune PixelGarage to your taste. These preferences are saved on this device and apply across
        the whole app.
      </p>

      <div className="space-y-4">
        <Row Icon={theme === "dark" ? Moon : Sun} title="Appearance" desc="Switch between the cozy Sunny Day and Night Drive themes.">
          <Segmented
            testid="setting-theme"
            value={theme}
            onChange={(v) => {
              if (v !== theme) toggleTheme();
            }}
            options={[
              { id: "light", label: "Light", Icon: Sun },
              { id: "dark", label: "Dark", Icon: Moon },
            ]}
          />
        </Row>

        <Row Icon={Zap} title="Reduced motion" desc="Turn off the background parallax drift and minimize animations.">
          <Switch
            data-testid="setting-reduced-motion"
            checked={settings.reducedMotion}
            onCheckedChange={(v) => updateSetting("reducedMotion", v)}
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

        <Row Icon={settings.defaultPrecision === "exact" ? MapPin : EyeOff} title="Default scan location" desc="Choose whether new scans tag your exact spot or an approximate area.">
          <Segmented
            testid="setting-precision"
            value={settings.defaultPrecision}
            onChange={(v) => updateSetting("defaultPrecision", v)}
            options={[
              { id: "exact", label: "Exact", Icon: MapPin },
              { id: "obscured", label: "Approx.", Icon: EyeOff },
            ]}
          />
        </Row>

        <Row Icon={Ruler} title="Distance units" desc="Units used for route distances across the app.">
          <Segmented
            testid="setting-units"
            value={settings.distanceUnit}
            onChange={(v) => updateSetting("distanceUnit", v)}
            options={[
              { id: "km", label: "Kilometers" },
              { id: "mi", label: "Miles" },
            ]}
          />
        </Row>
      </div>
    </div>
  );
}
