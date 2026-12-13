// Canonical catalogue of the vehicle types Art Garage recognizes as first-class
// categories, used by the Garage "Types" explorer, the Profile summary chip, and
// the Community type breakdown. Keep in sync with backend badges._TYPES and the
// AI recognition prompt in services/ai.py.
import {
  Car, Bike, Zap, Truck, Caravan, Bus, Forklift, Tractor, Mountain,
  Ship, Plane, TrainFront, Layers, ToyBrick,
  Rocket,
} from "lucide-react";

export const VEHICLE_TYPES = [
  { id: "Car", label: "Car", Icon: Car, thresholds: [1, 10, 25, 50],
    blurb: "Everyday sedans, coupes, SUVs and hot hatches." },
  { id: "Motorcycle", label: "Motorcycle", Icon: Bike, thresholds: [1, 5, 15],
    blurb: "Sport bikes, cruisers, tourers and dirt bikes." },
  { id: "Scooter", label: "Scooter", Icon: Zap, thresholds: [1, 5, 15],
    blurb: "Kick scooters, e-scooters, mopeds and step-throughs." },
  { id: "Bicycle", label: "Bicycle", Icon: Bike, thresholds: [1, 5, 15],
    blurb: "Pedal-powered road, mountain, BMX and city bikes." },
  { id: "Truck", label: "Truck", Icon: Truck, thresholds: [1, 5, 15],
    blurb: "Pickups, haulers and heavy rigs." },
  { id: "Van", label: "Van", Icon: Caravan, thresholds: [1, 5],
    blurb: "Cargo vans, campers and people-movers." },
  { id: "Bus", label: "Bus", Icon: Bus, thresholds: [1, 5],
    blurb: "City transit, coaches, school and double-deckers." },
  { id: "Utility", label: "Utility", Icon: Forklift, thresholds: [1, 5, 15],
    blurb: "Forklifts, loaders and construction machines." },
  { id: "Tractor", label: "Tractor", Icon: Tractor, thresholds: [1, 5],
    blurb: "Farm and agricultural workhorses." },
  { id: "Recreation", label: "Recreation", Icon: Mountain, thresholds: [1, 5, 15],
    blurb: "Golf carts, UTVs, snowmobiles and jet skis." },
  { id: "Boat", label: "Boat", Icon: Ship, thresholds: [1, 5, 15],
    blurb: "Speedboats, sailboats, yachts and watercraft." },
  { id: "Airplane", label: "Airplane", Icon: Plane, thresholds: [1, 5],
    blurb: "Airliners, props, jets and seaplanes." },
  { id: "Helicopter", label: "Helicopter", Icon: Plane, thresholds: [1, 3],
    blurb: "Rotorcraft of every rescue and touring kind." },
  { id: "Train", label: "Train", Icon: TrainFront, thresholds: [1, 3],
    blurb: "Steam, freight, passenger and high-speed rail." },
  { id: "Spacecraft", label: "Spacecraft", Icon: Rocket, thresholds: [1, 3],
    blurb: "Rockets, capsules, shuttles, rovers and satellites." },
  { id: "Diecast", label: "Diecast", Icon: ToyBrick, thresholds: [1, 5, 15, 30],
    blurb: "Toy and scale-model rides — Hot Wheels, Matchbox and more." },
  { id: "Other", label: "Other", Icon: Layers, thresholds: [1, 5, 10],
    blurb: "Surreys, skateboards and delightful oddball rides." },
];

export const VEHICLE_TYPE_COUNT = VEHICLE_TYPES.length; // 17

// How many of the 16 canonical types have at least one entry in a counts map.
export function caughtTypeCount(counts = {}) {
  return VEHICLE_TYPES.reduce((n, t) => n + ((counts[t.id] || 0) > 0 ? 1 : 0), 0);
}

// Next unmet milestone for a type given how many the user has, or null when maxed.
export function nextThreshold(type, count) {
  const t = VEHICLE_TYPES.find((x) => x.id === type);
  if (!t) return null;
  return t.thresholds.find((th) => count < th) ?? null;
}
