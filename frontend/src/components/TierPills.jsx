import { ShieldCheck, Heart, Gem } from "lucide-react";

// Owner/Admin are neutral role tags; Supporter is a thank-you, so it takes the celebration accent.
export const ROLE_PILL = "border-border bg-muted text-foreground";
export const SUPPORTER_PILL = "border-accent/50 bg-accent/10 text-accent";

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
      cls: ROLE_PILL,
    });
  }
  if (user.is_admin && !user.is_owner) {
    pills.push({
      key: "admin",
      Icon: ShieldCheck,
      label: "Admin",
      cls: ROLE_PILL,
    });
  }
  if (user.is_supporter) {
    pills.push({
      key: "supporter",
      Icon: Heart,
      label: "Supporter",
      cls: SUPPORTER_PILL,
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
          className={`inline-flex items-center gap-1 rounded-full border-2 px-2.5 py-1 font-fredoka text-detail font-bold ${p.cls || ""}`}
        >
          <p.Icon className="h-3.5 w-3.5" /> {p.label}
        </span>
      ))}
    </div>
  );
}
