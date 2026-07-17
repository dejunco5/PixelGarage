import { ScanLine, Warehouse, Map, Users, Route } from "lucide-react";

// The 5 core destinations, in display order (left→right). Scan sits in the
// center so it becomes the raised action button on the mobile bottom bar.
export const CORE_LINKS = [
  { to: "/routes", label: "Routes", icon: Route, testid: "nav-routes" },
  { to: "/map", label: "Map", icon: Map, testid: "nav-map" },
  { to: "/scan", label: "Scan", icon: ScanLine, testid: "nav-scan" },
  { to: "/feed", label: "Community", icon: Users, testid: "nav-feed" },
  { to: "/garage", label: "Garage", icon: Warehouse, testid: "nav-garage" },
];
