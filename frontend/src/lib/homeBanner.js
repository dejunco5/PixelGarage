// Resolves which cozy Home hero banner to show, based on local time of day and
// (optionally) the currently-active recognized holiday.

export function timeBucket(d = new Date()) {
  const h = d.getHours();
  if (h >= 5 && h < 8) return "dawn";
  if (h >= 8 && h < 17) return "day";
  if (h >= 17 && h < 20) return "sunset";
  return "night";
}

// Holiday ids that have their full dawn/day/sunset/night banner set generated
// under /public/banners/holidays/<id>/. Until an id is added here it gracefully
// falls back to the base time-of-day banner. Populated as art is produced.
export const HOLIDAY_BANNERS = new Set([
  "lunar", "diwali", "muertos", "christmas", "eid", "hanami", "carnival",
  "oktoberfest", "kwanzaa", "halloween", "holi", "midautumn", "midsummer",
  "nye", "stpatricks", "aprilfools",
]);

export function resolveBanner({ holidayId = null, now = new Date() } = {}) {
  const bucket = timeBucket(now);
  if (holidayId && HOLIDAY_BANNERS.has(holidayId)) {
    return { src: `/banners/holidays/${holidayId}/${bucket}.webp`, bucket, holidayId };
  }
  return { src: `/banners/${bucket}.webp`, bucket, holidayId: null };
}

// Time-of-day welcome copy (used when no holiday is active). `title` takes the
// first name. Kept warm + cozy to match PixelGarage's tone.
const TIME_GREETING = {
  dawn: {
    badge: "Good morning",
    title: (n) => `Rise and shine, ${n}!`,
    subtitle: "The streets are quiet and the light's just right — go catch an early gem.",
  },
  day: {
    badge: "Welcome back",
    title: (n) => `Rev up, ${n}!`,
    subtitle: "Your pixel garage is warmed up and ready — spot a fresh ride or hit the open road.",
  },
  sunset: {
    badge: "Good evening",
    title: (n) => `Golden hour, ${n}!`,
    subtitle: "Chase the last light — the best-looking rides come out at dusk.",
  },
  night: {
    badge: "Burning the midnight oil",
    title: (n) => `Night shift, ${n}?`,
    subtitle: "The garage glows after dark — reforge a sprite or plan tomorrow's drive.",
  },
};

// One festive message per holiday, shown throughout its active window regardless
// of the time of day. Falls back to a generic line built from the holiday label.
const HOLIDAY_GREETING = {
  lunar:       { badge: "Happy Lunar New Year", title: (n) => `Fortune favors the fast, ${n}!`, subtitle: "Ring in the new year — may your garage overflow with lucky rides." },
  diwali:      { badge: "Happy Diwali", title: (n) => `Light it up, ${n}!`, subtitle: "Celebrate the festival of lights with a dazzling new sprite." },
  muertos:     { badge: "Feliz Día de Muertos", title: (n) => `Ride to remember, ${n}!`, subtitle: "Honor the classics — marigolds, memories, and beautiful machines." },
  christmas:   { badge: "Season's greetings", title: (n) => `Merry motoring, ${n}!`, subtitle: "Cozy up the garage — there's a gift of a ride waiting to be spotted." },
  eid:         { badge: "Eid Mubarak", title: (n) => `Blessings and horsepower, ${n}!`, subtitle: "Celebrate Eid with a shining new addition to your collection." },
  hanami:      { badge: "Happy Hanami", title: (n) => `Bloom and vroom, ${n}!`, subtitle: "Cruise beneath the cherry blossoms and catch a petal-fresh sprite." },
  carnival:    { badge: "Feliz Carnaval", title: (n) => `Let's samba, ${n}!`, subtitle: "Rio's alive with color — bring that carnival energy to the streets." },
  oktoberfest: { badge: "Prost!", title: (n) => `Full throttle, ${n}!`, subtitle: "Raise a stein to the open Autobahn and a fresh ride." },
  kwanzaa:     { badge: "Joyous Kwanzaa", title: (n) => `Drive with purpose, ${n}!`, subtitle: "Celebrate heritage, community, and the road ahead." },
  halloween:   { badge: "Happy Halloween", title: (n) => `Spooky cruising, ${n}!`, subtitle: "Something wicked this way rolls — hunt down a haunting ride." },
  holi:        { badge: "Happy Holi", title: (n) => `Splash of color, ${n}!`, subtitle: "Throw some color on the streets and catch a vibrant new sprite." },
  midautumn:   { badge: "Happy Mid-Autumn", title: (n) => `Under the harvest moon, ${n}!`, subtitle: "Lanterns are glowing — take a moonlit cruise for a rare ride." },
  midsummer:   { badge: "Happy Midsummer", title: (n) => `Endless daylight, ${n}!`, subtitle: "The sun's barely setting — make the most of the longest days." },
  nye:         { badge: "Happy New Year's Eve", title: (n) => `Countdown to glory, ${n}!`, subtitle: "One last drive of the year — make it a memorable one." },
  stpatricks:  { badge: "Happy St. Patrick's", title: (n) => `Feeling lucky, ${n}?`, subtitle: "Chase a little green luck and a pot-of-gold ride." },
  aprilfools:  { badge: "Happy April Fools'", title: (n) => `No pranks, just rides, ${n}!`, subtitle: "Everything's a joke today — except that gorgeous ride you're about to spot. Probably." },
};

// Resolves the Home hero greeting. Holidays take priority (one message for the
// whole window); otherwise the copy follows the local time of day.
export function resolveGreeting({ holidayId = null, holidayLabel = "", firstName = "", now = new Date() } = {}) {
  const name = firstName || "driver";
  if (holidayId) {
    const g = HOLIDAY_GREETING[holidayId] || {
      badge: holidayLabel ? `Happy ${holidayLabel}` : "Happy holidays",
      title: (n) => `Celebrate on the road, ${n}!`,
      subtitle: "There's a festive ride out there with your name on it.",
    };
    return { badge: g.badge, title: g.title(name), subtitle: g.subtitle };
  }
  const g = TIME_GREETING[timeBucket(now)] || TIME_GREETING.day;
  return { badge: g.badge, title: g.title(name), subtitle: g.subtitle };
}
