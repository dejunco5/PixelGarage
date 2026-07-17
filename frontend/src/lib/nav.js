import { ScanLine, Warehouse, Map, Rss, Route } from "lucide-react";

// The 5 core destinations shown in the desktop top nav and the mobile bottom tab bar.
export const CORE_LINKS = [
  { to: "/scan", label: "Scan", icon: ScanLine, testid: "nav-scan" },
  { to: "/routes", label: "Routes", icon: Route, testid: "nav-routes" },
  { to: "/feed", label: "Community", icon: Rss, testid: "nav-feed" },
  { to: "/map", label: "Map", icon: Map, testid: "nav-map" },
  { to: "/garage", label: "Garage", icon: Warehouse, testid: "nav-garage" },
];
