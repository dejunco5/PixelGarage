import { PIN_ICON } from "@/lib/mapPins";

// The map pin's shape + icon at legend size (layer toggles, popup kickers): filled when `on`, outlined when off.
export default function PinGlyph({ kind, on = true, Icon = null, testid }) {
  const Glyph = Icon || PIN_ICON[kind];
  return (
    <span data-testid={testid} aria-hidden className={`map-pt glyph ${kind}${on ? "" : " off"}`}>
      <span className="map-pt-icon"><Glyph className="icon-sm" /></span>
    </span>
  );
}
