import { Gauge, Mountain, CarFront, Wrench, Building2, Plane, Anchor, TrainFront, Rocket, Bike, TreePine, Landmark } from "lucide-react";

// The 11 landmark categories (backend services/landmarks.CATEGORIES), in the approved order, with their icons.
export const LANDMARK_CATEGORIES = [
  { id: "race_tracks", label: "Race Tracks", Icon: Gauge },
  { id: "roads_passes", label: "Famous Roads & Passes", Icon: Mountain },
  { id: "car_culture", label: "Car-Culture Spots", Icon: CarFront },
  { id: "garages", label: "Historic Garages & Factories", Icon: Wrench },
  { id: "transport_museums", label: "Transport Museums", Icon: Building2 },
  { id: "airports", label: "Airports & Airfields", Icon: Plane },
  { id: "marinas_harbours", label: "Marinas & Harbours", Icon: Anchor },
  { id: "heritage_rail", label: "Heritage Railways & Stations", Icon: TrainFront },
  { id: "space", label: "Space Centres & Launch Sites", Icon: Rocket },
  { id: "cycling", label: "Velodromes & Cycling Landmarks", Icon: Bike },
  { id: "offroad", label: "Off-Road & Trail Parks", Icon: TreePine },
];

const BY_ID = Object.fromEntries(LANDMARK_CATEGORIES.map((c) => [c.id, c]));
export const categoryOf = (id) => BY_ID[id] || { id, label: "Landmark", Icon: Landmark };

// "City · Country" from the data (never reverse geocoded).
export const placeLine = (lm) => [lm?.city, lm?.country].filter(Boolean).join(" · ");

// Commons credit line, e.g. "Photo: Jane Doe · CC BY-SA 4.0".
export const creditLine = (photo) => (photo ? `Photo: ${photo.artist} · ${photo.licence}` : "");

// Passport stamp ink and angle, fixed per landmark (same on every reload), from celebration/place theme roles.
const INKS = ["hsl(var(--accent))", "hsl(var(--secondary))", "color-mix(in hsl, hsl(var(--accent)) 65%, hsl(var(--foreground)))"];
function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i += 1) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
export function stampStyle(id) {
  const h = hash(String(id || ""));
  return { ink: INKS[h % INKS.length], angle: ((h >>> 8) % 13) - 6 };
}
