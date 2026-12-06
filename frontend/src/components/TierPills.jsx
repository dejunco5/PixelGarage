import { ShieldCheck, Heart, Gem } from "lucide-react";

// Renders status badges for a user (Owner, Admin, admin-granted Supporter).
// Owner is a prestige status (the app's bootstrap account) shown above all
// others; Owner always has admin capabilities too, so the separate Admin
// pill is skipped for Owner.
export default function TierPills({ user, testidPrefix = "tier", className = "" }) {
  if (!user) return null;
  const pills = [];
  if (user.is_owner) {
    pills.push({
      key: "owner",
      Icon: Gem,
      label: "Owner",
      style: {
        borderColor: "rgba(139,92,246,0.55)",
        background: "rgba(139,92,246,0.15)",
        color: "#7c3aed",
      },
    });
  }
  if (user.is_admin && !user.is_owner) {
    pills.push({
      key: "admin",
      Icon: ShieldCheck,
      label: "Admin",
      cls: "border-secondary/50 bg-secondary/10 text-secondary",
    });
  }
  if (user.is_supporter) {
    pills.push({
      key: "supporter",
      Icon: Heart,
      label: "Supporter",
      style: {
        borderColor: "rgba(245,179,1,0.55)",
        background: "rgba(245,179,1,0.14)",
        color: "#b07d00",
      },
    });
  }
  if (!pills.length) return null;

  return (
    <div className={`flex flex-wrap gap-2 ${className}`}>
      {pills.map((p) => (
        <span
          key={p.key}
          data-testid={`${testidPrefix}-${p.key}-badge`}
          style={p.style}
          className={`inline-flex items-center gap-1 rounded-full border-2 px-2.5 py-1 font-fredoka text-xs font-bold ${p.cls || ""}`}
        >
          <p.Icon className="h-3.5 w-3.5" /> {p.label}
        </span>
      ))}
    </div>
  );
}
