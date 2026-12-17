import {
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap,
  BatteryCharging, Compass, Lock, HelpCircle, Layers, Medal, Star, Rocket,
  CarFront, Bike, Truck, Ship, Shapes, Plane, Fan, TrainFront, Bus, Caravan,
  Tractor, Boxes, Palette, Globe, Shield, Route, Navigation, Milestone, Fuel,
  Flag, Radio, MousePointerClick, Upload, Key, Repeat, CloudRain, Snowflake,
  CloudSun, MapPin, Map, CalendarCheck, Moon, Sunrise, KeyRound, CalendarDays,
  Gift, Target, Crosshair, GitBranch, Dna, Forklift, Mountain,
  CalendarPlus, CalendarHeart, MapPinCheck, MapPinned, Camera, Images, Aperture, MessageCircle, MessagesSquare, MessageCircleHeart,
  Flower, PartyPopper, Beer, Ghost, Clover, Sun, Gem, Wrench, Puzzle, Eye, Stamp, ToyBrick, Clapperboard,
  Grid3x3, Droplet, Brush, Pencil, Scissors, Triangle, LayoutGrid, Wand2, Ruler,
  Swords, Laugh, Hand, Axe, FlameKindling, Anchor, Landmark, Blocks, BookOpen, Shirt, Sunset, Package, Hexagon, SprayCan, Monitor, Paintbrush, PenTool, Printer, Hammer, Pickaxe, Building2, TreePine,
} from "lucide-react";
import { tierColor, tierLabel } from "@/lib/badges";

const ICONS = {
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap,
  BatteryCharging, Compass, Layers, Medal, Star, Rocket, CarFront, Bike, Truck,
  Ship, Shapes, Plane, Fan, TrainFront, Bus, Caravan, Tractor, Boxes, Palette,
  Globe, Shield, Route, Navigation, Milestone, Fuel, Flag, Radio,
  MousePointerClick, Upload, Key, Repeat, CloudRain, Snowflake, CloudSun,
  MapPin, Map, CalendarCheck, Moon, Sunrise, KeyRound, CalendarDays, Gift,
  Target, Crosshair, GitBranch, Dna, Forklift, Mountain,
  CalendarPlus, CalendarHeart, MapPinCheck, MapPinned, Camera, Images, Aperture, MessageCircle, MessagesSquare, MessageCircleHeart,
  Flower, PartyPopper, Beer, Ghost, Clover, Sun, Gem, Wrench, Puzzle, Eye, Stamp, ToyBrick, Clapperboard,
  Grid3x3, Droplet, Brush, Pencil, Scissors, Triangle, LayoutGrid, Wand2, Ruler,
  Swords, Laugh, Hand, Axe, FlameKindling, Anchor, Landmark, Blocks, BookOpen, Shirt, Sunset, Package, Hexagon, SprayCan, Monitor, Paintbrush, PenTool, Printer, Hammer, Pickaxe, Building2, TreePine,
};

export function badgeIcon(name) {
  return ICONS[name] || Sparkles;
}

export default function BadgeCard({ badge, mystery = false, isNew = false, onSelect = null }) {
  const Icon = ICONS[badge.icon] || Sparkles;
  const earned = badge.earned;
  const color = tierColor(badge.tier);
  const p = badge.progress;
  const inProgress = !earned && p && p.current > 0 && p.target;
  const pct = inProgress ? Math.min(100, Math.round((p.current / p.target) * 100)) : 0;
  const clickable = earned && typeof onSelect === "function";
  const open = clickable ? () => onSelect(badge) : undefined;

  // Mystery mode: hide unearned badge identity to spark discovery — unless it's
  // already in progress, in which case reveal it as a concrete next goal.
  if (mystery && !earned && !inProgress) {
    return (
      <div
        data-testid={`badge-${badge.id}`}
        data-earned="false"
        className="card-cozy flex flex-col items-center gap-2 border-dashed p-4 text-center opacity-80"
      >
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl border-2 border-dashed border-border bg-muted text-muted-foreground">
          <HelpCircle className="icon-art" />
        </div>
        <p className="font-data text-section text-muted-foreground">?????</p>
        <p className="font-nunito text-detail leading-snug text-muted-foreground">
          Keep scanning to reveal this badge.
        </p>
        <span className="mt-1 font-data text-body text-muted-foreground">
          Locked
        </span>
      </div>
    );
  }

  return (
    <div
      data-testid={`badge-${badge.id}`}
      data-earned={earned ? "true" : "false"}
      role={clickable ? "button" : undefined}
      tabIndex={clickable ? 0 : undefined}
      onClick={open}
      onKeyDown={
        clickable
          ? (e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                open();
              }
            }
          : undefined
      }
      className={`card-cozy relative flex flex-col items-center gap-2 p-4 text-center transition-transform duration-200 hover:-translate-y-1 ${
        earned ? "" : "opacity-70"
      } ${clickable ? "cursor-pointer" : ""} ${isNew ? "badge-glow" : ""}`}
      style={isNew ? { "--glow": color } : undefined}
    >
      {isNew && (
        <span
          data-testid={`badge-new-${badge.id}`}
          className="absolute -right-1.5 -top-1.5 z-10 rounded-full border border-background px-1.5 py-0.5 font-data text-fine leading-none text-background"
          style={{ background: color }}
        >
          New
        </span>
      )}
      <div
        className="flex h-16 w-16 items-center justify-center rounded-2xl border-2"
        style={{
          borderColor: earned ? color : "hsl(var(--border))",
          background: earned ? `${color}22` : "hsl(var(--muted))",
          color: earned ? color : "hsl(var(--muted-foreground))",
        }}
      >
        {earned ? <Icon className="icon-art" /> : <Lock className="icon-xl" />}
      </div>
      <p className="font-data text-section text-foreground">
        {badge.name}
      </p>
      <p className="font-nunito text-detail leading-snug text-muted-foreground">
        {badge.description}
      </p>
      {earned ? (
        <span
          className="mt-1 font-data text-body"
          style={{ color }}
        >
          {tierLabel(badge.tier)} · Unlocked
        </span>
      ) : inProgress ? (
        <div className="mt-1 w-full" data-testid={`badge-progress-${badge.id}`}>
          <div className="mb-1 flex items-center justify-between font-data text-fine text-muted-foreground">
            <span>{Math.min(p.current, p.target)}/{p.target}</span>
            <span>{pct}%</span>
          </div>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
            <div
              className="h-full rounded-full transition-[width] duration-500"
              style={{ width: `${Math.max(pct, 4)}%`, background: color }}
            />
          </div>
        </div>
      ) : (
        <span className="mt-1 font-data text-body text-muted-foreground">
          Locked
        </span>
      )}
    </div>
  );
}
