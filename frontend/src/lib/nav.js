import { Home, Plus, Warehouse, Map, Users } from "lucide-react";

// The 5 core destinations, in display order (left→right). The center item is the
// "Create" action (raised + button on mobile, dropdown on desktop) that opens
// Capture a vehicle / Log a route / Host an event. `to: "/capture"` is kept as
// its stable identifier; BottomTabBar and Layout special-case it.
export const CORE_LINKS = [
  { to: "/home", label: "Home", icon: Home, testid: "nav-home" },
  { to: "/map", label: "Map", icon: Map, testid: "nav-map" },
  { to: "/capture", label: "Create", icon: Plus, testid: "nav-capture" },
  { to: "/feed", label: "Community", icon: Users, testid: "nav-feed" },
  { to: "/garage", label: "Garage", icon: Warehouse, testid: "nav-garage" },
];
