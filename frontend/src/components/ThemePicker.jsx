import { Check, Sun, Moon } from "lucide-react";
import { THEMES } from "@/lib/themes";

function Swatch({ theme, active, onSelect }) {
  const { swatch } = theme;
  return (
    <button
      data-testid={`theme-option-${theme.id}`}
      onClick={() => onSelect(theme.id)}
      aria-pressed={active}
      className={`group relative flex flex-col gap-2 rounded-2xl border-2 p-3 text-left transition-transform duration-150 hover:-translate-y-0.5 ${
        active ? "border-primary" : "border-border hover:border-muted-foreground/40"
      }`}
    >
      {active && (
        <span
          data-testid={`theme-active-${theme.id}`}
          className="absolute right-2 top-2 flex h-5 w-5 items-center justify-center rounded-full bg-primary text-primary-foreground"
        >
          <Check className="h-3 w-3" strokeWidth={3} />
        </span>
      )}
      {/* Mini palette preview */}
      <div
        className="flex h-14 w-full items-center gap-1.5 overflow-hidden rounded-xl border border-border/60 px-2.5"
        style={{ background: swatch.bg }}
      >
        <span className="h-6 w-6 rounded-full shadow-sm" style={{ background: swatch.primary }} />
        <span className="h-4 w-4 rounded-full shadow-sm" style={{ background: swatch.accent }} />
      </div>
      <span className="font-fredoka text-sm font-semibold text-foreground">{theme.label}</span>
    </button>
  );
}

export default function ThemePicker({ value, onChange, auto = false, lightTheme, darkTheme }) {
  const light = THEMES.filter((t) => t.mode === "light");
  const dark = THEMES.filter((t) => t.mode === "dark");

  // In auto mode both chosen palettes are "selected"; otherwise the single active one.
  const isActive = (id) =>
    auto ? id === lightTheme || id === darkTheme : id === value;

  return (
    <div data-testid="theme-picker" className="space-y-5">
      <div>
        <div className="mb-2 flex items-center gap-2 font-vt323 text-sm uppercase tracking-widest text-muted-foreground">
          <Sun className="h-4 w-4" /> Light
        </div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          {light.map((t) => (
            <Swatch key={t.id} theme={t} active={isActive(t.id)} onSelect={onChange} />
          ))}
        </div>
      </div>
      <div>
        <div className="mb-2 flex items-center gap-2 font-vt323 text-sm uppercase tracking-widest text-muted-foreground">
          <Moon className="h-4 w-4" /> Dark
        </div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          {dark.map((t) => (
            <Swatch key={t.id} theme={t} active={isActive(t.id)} onSelect={onChange} />
          ))}
        </div>
      </div>
    </div>
  );
}
