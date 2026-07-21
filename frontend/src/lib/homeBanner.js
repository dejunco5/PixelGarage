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
