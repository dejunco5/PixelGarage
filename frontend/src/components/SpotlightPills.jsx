import { useNavigate } from "react-router-dom";
import { Gem, Heart } from "lucide-react";

// Spotlight pills shown when a vehicle currently appears in the community
// Rarest Finds (diamond) or Most Loved / Top Likes (heart) sections. Each pill
// shows a static count/rank and, when tapped, jumps to that section in the
// Community Discover panel (and closes any popup via onNavigate).
export default function SpotlightPills({
  rarest,
  topLiked,
  rarestCount,
  lovedRank,
  vehicleId,
  testidPrefix = "spotlight",
  className = "",
  onNavigate,
}) {
  const navigate = useNavigate();
  if (!rarest && !topLiked) return null;
  const pill =
    "flex items-center gap-1 rounded-full border-2 border-primary bg-primary/15 px-2 py-0.5 font-fredoka text-[10px] font-semibold text-primary transition-transform hover:-translate-y-0.5 active:scale-95";
  const go = (e, panel) => {
    e.stopPropagation();
    onNavigate?.();
    const t = Date.now();
    // When we know the vehicle, deep-link to its exact tile so the focusTile
    // poller centers + flashes it and keeps re-centering as late content (ads)
    // grows the page. Otherwise fall back to scrolling to the whole section.
    if (vehicleId) {
      const kind = panel === "rarest" ? "rarest" : "loved";
      navigate(`/feed?view=discover&focusTile=${vehicleId}&focusKind=${kind}&t=${t}`);
    } else {
      navigate(`/feed?view=discover&panel=${panel}&t=${t}`);
    }
  };
  const rareLabel =
    rarestCount == null
      ? "Rarest"
      : rarestCount <= 1
      ? "Rarest · only 1 spotted"
      : `Rarest · ${rarestCount} spotted`;
  return (
    <div
      data-testid={`${testidPrefix}-spotlight`}
      className={`flex flex-wrap items-center gap-1.5 ${className}`}
    >
      {rarest && (
        <button
          type="button"
          data-testid={`${testidPrefix}-pill-rarest`}
          onClick={(e) => go(e, "rarest")}
          className={pill}
          title="See it in the community's Rarest Finds"
        >
          <Gem className="h-3 w-3 fill-primary/20" /> {rareLabel}
        </button>
      )}
      {topLiked && (
        <button
          type="button"
          data-testid={`${testidPrefix}-pill-liked`}
          onClick={(e) => go(e, "loved")}
          className={pill}
          title="See it in the community's Most Loved"
        >
          <Heart className="h-3 w-3 fill-primary/20" /> Most loved{lovedRank ? ` · #${lovedRank}` : ""}
        </button>
      )}
    </div>
  );
}
