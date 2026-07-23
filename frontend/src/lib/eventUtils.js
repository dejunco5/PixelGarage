export const EVENT_TYPES = [
  "Cars & Coffee",
  "Show",
  "Meet",
  "Track Day",
  "Auction",
  "Cruise",
  "Bike Night",
  "Group Ride",
  "Off-Road",
  "Fly-In",
  "On the Water",
  "Rally",
  "Other",
];

import { Coffee, Trophy, Users, Flag, Gavel, Route, CalendarDays, Bike, Waypoints, Mountain, Plane, Sailboat, Timer } from "lucide-react";

export const EVENT_TYPE_ICONS = {
  "Cars & Coffee": Coffee,
  Show: Trophy,
  Meet: Users,
  "Track Day": Flag,
  Auction: Gavel,
  Cruise: Route,
  "Bike Night": Bike,
  "Group Ride": Waypoints,
  "Off-Road": Mountain,
  "Fly-In": Plane,
  "On the Water": Sailboat,
  Rally: Timer,
  Other: CalendarDays,
};

export function eventTypeIcon(type) {
  return EVENT_TYPE_ICONS[type] || CalendarDays;
}

export const RECURRENCE_OPTIONS = [
  { id: "none", label: "Does not repeat" },
  { id: "daily", label: "Daily" },
  { id: "weekly", label: "Weekly" },
  { id: "biweekly", label: "Every 2 weeks" },
  { id: "monthly", label: "Monthly" },
];

const RECUR_SHORT = {
  daily: "Repeats daily",
  weekly: "Repeats weekly",
  biweekly: "Repeats every 2 weeks",
  monthly: "Repeats monthly",
};

export function recurrenceLabel(freq) {
  return RECUR_SHORT[freq] || "";
}

// The date to DISPLAY for an event: the next occurrence for recurring events,
// falling back to the base start.
export function eventStart(ev) {
  return ev?.next_start_at || ev?.start_at;
}
export function eventEnd(ev) {
  return ev?.next_end_at || ev?.end_at;
}

export function eventDateBadge(iso) {
  try {
    const d = new Date(iso);
    return d
      .toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })
      .toUpperCase();
  } catch {
    return "";
  }
}

export function eventTime(iso) {
  try {
    return new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  } catch {
    return "";
  }
}

export function eventWhenLong(startIso, endIso) {
  try {
    const s = new Date(startIso);
    const datePart = s.toLocaleDateString(undefined, {
      weekday: "short",
      month: "short",
      day: "numeric",
      year: "numeric",
    });
    let out = `${datePart} · ${eventTime(startIso)}`;
    if (endIso) {
      const e = new Date(endIso);
      const sameDay = s.toDateString() === e.toDateString();
      out += sameDay
        ? ` – ${eventTime(endIso)}`
        : ` → ${e.toLocaleDateString(undefined, { month: "short", day: "numeric" })} ${eventTime(endIso)}`;
    }
    return out;
  } catch {
    return "";
  }
}

// ISO → value for <input type="datetime-local"> in the viewer's local time.
export function isoToLocalInput(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function fmtDistanceAway(km) {
  if (km == null) return null;
  let unit = "km";
  try {
    if (localStorage.getItem("pg-distance-unit") === "mi") unit = "mi";
  } catch {
    /* ignore */
  }
  if (unit === "mi") {
    const mi = km * 0.621371;
    return mi < 10 ? `${mi.toFixed(1)} mi away` : `${Math.round(mi)} mi away`;
  }
  return km < 10 ? `${km.toFixed(1)} km away` : `${Math.round(km)} km away`;
}
