import { ScanLine } from "lucide-react";
import { PILL_BASE, PILL_SIZE, PILL_ICON } from "@/components/InfoBlocks";

// Marks a vehicle whose details were identified by AI (not typed in by hand). Shared pill style.
export default function ScannedTag({ item, className = "", size = "md", testid = "scanned-tag" }) {
  if (!item || item.scanned === false || !item.vehicle_type || item.vehicle_type === "None") return null;
  return (
    <span data-testid={testid} title="Identified by AI"
      className={`${PILL_BASE} ${PILL_SIZE[size]} border-secondary/50 bg-secondary/10 text-secondary ${className}`}>
      <ScanLine className={PILL_ICON[size]} /> Scanned
    </span>
  );
}
