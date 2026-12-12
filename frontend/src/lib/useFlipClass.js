import { useRef } from "react";

// Fade on first show; flip once the member has toggled artwork/photo.
export default function useFlipClass(mode) {
  const first = useRef(mode);
  const toggled = useRef(false);
  if (mode !== first.current) toggled.current = true;
  return toggled.current ? "media-flip" : "animate-in fade-in duration-300";
}
