import { useNavigate } from "react-router-dom";
import { Gem, Heart } from "lucide-react";

// Spotlight pills shown when a vehicle currently appears in the community
// Rarest Finds (diamond) or Most Loved / Top Likes (heart) sections.
// Styled to mimic a *selected* reaction pill. Tapping jumps to that section
// in the Community panel so owners can see their car being celebrated.
export default function SpotlightPills({ rarest, topLiked, testidPrefix = "spotlight", className = "" }) {
  const navigate = useNavigate();
  if (!rarest && !topLiked) return null;
  const pill =
    "flex items-center gap-1 rounded-full border-2 border-primary bg-primary/15 px-2 py-0.5 font-fredoka text-[10px] font-semibold text-primary transition-transform hover:-translate-y-0.5 active:scale-95";
  const go = (e, panel) => {
    e.stopPropagation();
    navigate(`/feed?view=discover&panel=${panel}`);
  };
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
          <Gem className="h-3 w-3 fill-primary/20" /> Rarest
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
          <Heart className="h-3 w-3 fill-primary/20" /> Most loved
        </button>
      )}
    </div>
  );
}
