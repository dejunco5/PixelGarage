export const EVENT_TYPES = [
  "Cars & Coffee",
  "Show",
  "Meet",
  "Track Day",
  "Auction",
  "Cruise",
  "Other",
];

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

export function fmtMiles(km) {
  if (km == null) return null;
  const mi = km * 0.621371;
  return mi < 10 ? `${mi.toFixed(1)} mi away` : `${Math.round(mi)} mi away`;
}
