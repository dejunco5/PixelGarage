// Preset "vibe" tags for routes — quick descriptors for discovery/filtering.
export const ROUTE_TAGS = [
  { id: "scenic", label: "Scenic" },
  { id: "twisty", label: "Twisty" },
  { id: "coastal", label: "Coastal" },
  { id: "city", label: "City" },
  { id: "highway", label: "Highway" },
  { id: "offroad", label: "Off-road" },
  { id: "sunset", label: "Sunset" },
  { id: "chill", label: "Chill" },
  { id: "traffic", label: "Traffic" },
  { id: "epic", label: "Epic" },
];

export const ROUTE_TAG_IDS = ROUTE_TAGS.map((t) => t.id);
export const ROUTE_TAG_MAP = Object.fromEntries(ROUTE_TAGS.map((t) => [t.id, t.label]));
export const MAX_ROUTE_TAGS = 5;
