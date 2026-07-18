// Combined "Livery / Color" filter helpers.
// value: "all" | "__any__" (any livery) | "l:<livery>" | "c:<color>"
export function paintParams(value) {
  if (!value || value === "all") return { livery: "all", color: "all" };
  if (value === "__any__") return { livery: "__any__", color: "all" };
  if (value.startsWith("l:")) return { livery: value.slice(2), color: "all" };
  if (value.startsWith("c:")) return { livery: "all", color: value.slice(2) };
  return { livery: "all", color: "all" };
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

export function paintActive(value) {
  return value && value !== "all" ? 1 : 0;
}
