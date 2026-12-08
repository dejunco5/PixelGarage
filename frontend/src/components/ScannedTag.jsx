import { ScanLine } from "lucide-react";

// Marks a vehicle whose details were identified by AI (not typed in by hand).
export default function ScannedTag({ item, className = "", testid = "scanned-tag" }) {
  if (!item || item.scanned === false || !item.vehicle_type || item.vehicle_type === "None") return null;
  return (
    <span
      data-testid={testid}
      title="Identified by AI"
      className={`inline-flex items-center gap-1 rounded-full border-2 border-border bg-card/90 px-2 py-0.5 font-vt323 text-[13px] uppercase tracking-wider text-secondary backdrop-blur-sm ${className}`}
    >
      <ScanLine className="h-3 w-3" /> Scanned
    </span>
  );
}
