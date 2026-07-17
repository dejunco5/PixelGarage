import { Heart, HandMetal, Eye } from "lucide-react";

// Community reactions — single reaction per user per card (heart = like).
// Line-art icons to match the rest of the app.
export const REACTIONS = [
  { key: "heart", Icon: Heart, label: "Love" },
  { key: "rock", Icon: HandMetal, label: "Rock on" },
  { key: "eyes", Icon: Eye, label: "Eyes on this" },
];

export const EMPTY_COUNTS = { heart: 0, rock: 0, eyes: 0 };
