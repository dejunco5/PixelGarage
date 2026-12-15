// Body style labels (ids match services.ai.BODY_STYLES on the backend).
const LABELS = { suv: "SUV", minivan: "Minivan" };
export const bodyLabel = (id) => LABELS[id] || (id ? id[0].toUpperCase() + id.slice(1) : "");

// FilterSortMenu section for body style; hidden until something has one. Items with none never match.
export function bodySections({ value, onChange, counts }) {
  const all = { ...Object.fromEntries((value || []).map((id) => [id, 0])), ...(counts || {}) };  // keep picked styles visible
  const entries = Object.entries(all).filter(([id, n]) => n > 0 || value?.includes(id)).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  if (!entries.length) return [];
  return [{
    key: "body",
    label: "Body style",
    multi: true,
    value,
    onChange,
    defaultId: "all",
    options: [{ id: "all", label: "All" }, ...entries.map(([id, count]) => ({ id, label: bodyLabel(id), count }))],
  }];
}
