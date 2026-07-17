import { Gem, Heart } from "lucide-react";

// Spotlight pills shown when a vehicle currently appears in the community
// Rarest Finds (diamond) or Most Loved / Top Likes (heart) sections.
// Styled to mimic a *selected* reaction pill.
export default function SpotlightPills({ rarest, topLiked, testidPrefix = "spotlight", className = "" }) {
  if (!rarest && !topLiked) return null;
  const pill =
    "flex items-center gap-1 rounded-full border-2 border-primary bg-primary/15 px-2 py-0.5 font-fredoka text-[10px] font-semibold text-primary";
  return (
    <div
      data-testid={`${testidPrefix}-spotlight`}
      className={`flex flex-wrap items-center gap-1.5 ${className}`}
    >
      {rarest && (
        <span data-testid={`${testidPrefix}-pill-rarest`} className={pill} title="One of the community's rarest finds">
          <Gem className="h-3 w-3 fill-primary/20" /> Rarest
        </span>
      )}
      {topLiked && (
        <span data-testid={`${testidPrefix}-pill-liked`} className={pill} title="Among the most loved">
          <Heart className="h-3 w-3 fill-primary/20" /> Most loved
        </span>
      )}
    </div>
  );
}
