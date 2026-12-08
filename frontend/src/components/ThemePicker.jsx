import { Check, Sun, Moon, Sparkles, PartyPopper } from "lucide-react";
import { THEMES } from "@/lib/themes";

function Swatch({ theme, active, onSelect }) {
  const { swatch } = theme;
  return (
    <button
      data-testid={`theme-option-${theme.id}`}
      onClick={() => onSelect(theme.id)}
      aria-pressed={active}
      title={theme.label}
      className={`group relative flex items-center gap-2 rounded-xl border-2 p-1.5 pr-2 text-left transition-transform duration-150 hover:-translate-y-0.5 ${
        active ? "border-primary" : "border-border hover:border-muted-foreground/40"
      }`}
    >
      {/* Mini palette preview */}
      <span
        className="flex h-8 w-9 shrink-0 items-center justify-center gap-1 overflow-hidden rounded-lg border border-border/60"
        style={{ background: swatch.bg }}
      >
        <span className="h-3.5 w-3.5 rounded-full shadow-sm" style={{ background: swatch.primary }} />
        <span className="h-2 w-2 rounded-full shadow-sm" style={{ background: swatch.accent }} />
      </span>
      <span className="min-w-0 flex-1 leading-tight line-clamp-2 font-fredoka text-xs font-semibold text-foreground">
        {theme.label}
      </span>
      {active && (
        <span
          data-testid={`theme-active-${theme.id}`}
          className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground"
        >
          <Check className="h-2.5 w-2.5" strokeWidth={3} />
        </span>
      )}
    </button>
  );
}

export default function ThemePicker({ value, onChange, auto = false, lightTheme, darkTheme, unlocked = [], seasonalIds = [] }) {
  const light = THEMES.filter((t) => t.mode === "light" && !t.secret && !t.season);
  const dark = THEMES.filter((t) => t.mode === "dark" && !t.secret && !t.season);
  const secret = THEMES.filter((t) => t.secret && unlocked.includes(t.id));
  const seasonal = THEMES.filter((t) => t.season && seasonalIds.includes(t.id));

  // In auto mode both chosen palettes are "selected"; otherwise the single active one.
  const isActive = (id) =>
    auto ? id === lightTheme || id === darkTheme : id === value;

  return (
    <div data-testid="theme-picker" className="space-y-3">
      <div>
        <div className="mb-1.5 flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
          <Sun className="h-3.5 w-3.5" /> Light
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
          {light.map((t) => (
            <Swatch key={t.id} theme={t} active={isActive(t.id)} onSelect={onChange} />
          ))}
        </div>
      </div>
      <div>
        <div className="mb-1.5 flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
          <Moon className="h-3.5 w-3.5" /> Dark
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
          {dark.map((t) => (
            <Swatch key={t.id} theme={t} active={isActive(t.id)} onSelect={onChange} />
          ))}
        </div>
      </div>
      {seasonal.length > 0 && (
        <div data-testid="theme-seasonal-section">
          <div className="mb-1.5 flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-widest text-primary">
            <PartyPopper className="h-3.5 w-3.5" /> Seasonal
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            {seasonal.map((t) => (
              <Swatch key={t.id} theme={t} active={value === t.id} onSelect={onChange} />
            ))}
          </div>
        </div>
      )}
      {secret.length > 0 && (
        <div data-testid="theme-secret-section">
          <div className="mb-1.5 flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-widest text-primary">
            <Sparkles className="h-3.5 w-3.5" /> Secret
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            {secret.map((t) => (
              <Swatch key={t.id} theme={t} active={value === t.id} onSelect={onChange} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
