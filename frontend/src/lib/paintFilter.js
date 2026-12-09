// Combined "Livery / Color" filter helpers.
// value: array of ids — "__any__" (any livery) | "l:<livery>" | "c:<color>"
// (single-string values are still accepted for back-compat).
export function paintParams(values) {
  const arr = Array.isArray(values)
    ? values
    : values && values !== "all"
    ? [values]
    : [];
  const liveries = [];
  const colors = [];
  for (const v of arr) {
    if (v === "__any__") liveries.push("__any__");
    else if (typeof v === "string" && v.startsWith("l:")) liveries.push(v.slice(2));
    else if (typeof v === "string" && v.startsWith("c:")) colors.push(v.slice(2));
  }
  return { livery: liveries.join(","), color: colors.join(",") };
}

// Flat option list for the FilterSortMenu: All, [Any livery + each livery], each color.
export function paintOptions({ liveryCounts = {}, colorCounts = {}, liveryTotal = 0 }) {
  const opts = [{ id: "all", label: "All" }];
  const lv = Object.entries(liveryCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const cl = Object.entries(colorCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  if (lv.length) {
    opts.push({ id: "__any__", label: "Any livery", count: liveryTotal });
    lv.forEach(([name, count]) => opts.push({ id: `l:${name}`, label: name, count }));
  }
  cl.forEach(([name, count]) => opts.push({ id: `c:${name}`, label: name, count }));
  return opts;
}

export function paintActive(values) {
  if (Array.isArray(values)) return values.length;
  return values && values !== "all" ? 1 : 0;
}
