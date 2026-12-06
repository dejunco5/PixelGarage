import { Home, Camera, Warehouse, Map, Users } from "lucide-react";

// The 5 core destinations, in display order (left→right). Scan sits in the
// center so it becomes the raised action button on the mobile bottom bar.
// Home replaces the old top-level "Routes" launcher (route creation now lives
// in Garage → Routes tab), keeping the mobile bar balanced 2 · center · 2.
export const CORE_LINKS = [
  { to: "/home", label: "Home", icon: Home, testid: "nav-home" },
  { to: "/map", label: "Map", icon: Map, testid: "nav-map" },
  { to: "/capture", label: "Capture", icon: Camera, testid: "nav-capture" },
  { to: "/feed", label: "Community", icon: Users, testid: "nav-feed" },
  { to: "/garage", label: "Garage", icon: Warehouse, testid: "nav-garage" },
];
