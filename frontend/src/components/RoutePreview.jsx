import { Route as RouteIcon } from "lucide-react";

// Lightweight SVG "minimap" of a route path (no map tiles) — fast for grids & popups.
export default function RoutePreview({ path = [], className = "" }) {
  const pts = (path || []).filter((p) => p && p.lat != null && p.lng != null);

  if (pts.length < 2) {
    return (
      <div className={`flex items-center justify-center text-muted-foreground ${className}`}>
        <RouteIcon className="h-8 w-8 opacity-40" />
      </div>
    );
  }

  const lats = pts.map((p) => p.lat);
  const lngs = pts.map((p) => p.lng);
  const minLat = Math.min(...lats), maxLat = Math.max(...lats);
  const minLng = Math.min(...lngs), maxLng = Math.max(...lngs);
  const W = 100, H = 60, pad = 8;
  const spanLat = maxLat - minLat || 1e-6;
  const spanLng = maxLng - minLng || 1e-6;
  const s = Math.min((W - 2 * pad) / spanLng, (H - 2 * pad) / spanLat);
  const offX = (W - spanLng * s) / 2;
  const offY = (H - spanLat * s) / 2;
  const proj = (p) => [offX + (p.lng - minLng) * s, H - (offY + (p.lat - minLat) * s)];

  const d = pts
    .map(proj)
    .map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`)
    .join(" ");
  const [sx, sy] = proj(pts[0]);
  const [ex, ey] = proj(pts[pts.length - 1]);

  return (
    <svg
      viewBox="0 0 100 60"
      preserveAspectRatio="xMidYMid meet"
      className={className}
      data-testid="route-preview"
    >
      <path
        d={d}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinejoin="round"
        strokeLinecap="round"
        className="text-primary"
      />
      <circle cx={sx} cy={sy} r="3" fill="#22c55e" stroke="#fff" strokeWidth="1" />
      <circle cx={ex} cy={ey} r="3" fill="#ef4444" stroke="#fff" strokeWidth="1" />
    </svg>
  );
}
