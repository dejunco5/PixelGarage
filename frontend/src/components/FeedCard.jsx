import { useState, useEffect } from "react";
import { useLocation } from "react-router-dom";
import { mediaUrl } from "@/lib/api";
import CardMediaToggle from "@/components/CardMediaToggle";
import useFlipClass from "@/lib/useFlipClass";
import SpriteVignette from "@/components/SpriteVignette";
import ReactionBar from "@/components/ReactionBar";
import SpotlightPills from "@/components/SpotlightPills";
import { useSettings } from "@/context/SettingsContext";
import CardCredit from "@/components/CardCredit";
import RarityBadge from "@/components/RarityBadge";
import KindPills from "@/components/KindPills";
import { tierFromScore } from "@/lib/rarity";
import { TypeLine } from "@/lib/kind";
import CommentCount from "@/components/CommentCount";
import CommunityVehicleInfo from "@/components/CommunityVehicleInfo";

// Community vehicle card. Tapping it opens the same vehicle info page as the Garage,
// with the owner's notes, routes, hearts and comments.
export default function FeedCard({ item: initial, hint = false, spotlight, onSpotlightNavigate }) {
  const [item, setItem] = useState(initial);
  useEffect(() => setItem(initial), [initial]);
  const location = useLocation();
  const { settings } = useSettings();
  const [deleted, setDeleted] = useState(false);
  const hasSprite = Boolean(item.sprite_image);
  const [mode, setMode] = useState(
    hasSprite && settings.defaultMedia === "sprite" ? "sprite" : "photo"
  );
  const [tilt, setTilt] = useState(hint);
  // Comment/mention notifications deep-link with ?focus=<id>&comments=1 to open the comments.
  const q = new URLSearchParams(location.search);
  const focusComments = q.get("comments") === "1" && q.get("focus") === item.id;
  const [open, setOpen] = useState(focusComments ? { rect: null } : null);
  // A comment alert tapped while already on the feed changes the URL, not the card.
  useEffect(() => {
    if (focusComments) setOpen((o) => o || { rect: null });
  }, [focusComments, location.key]);
  const img = mediaUrl(mode === "sprite" && hasSprite ? item.sprite_image : item.original_image);
  const flipCls = useFlipClass(mode);
  const rarity = item.rarity_score != null ? {
    tier: tierFromScore(item.rarity_score), score: item.rarity_score, reason: item.rarity_reason || null,
    kind: item.is_toy ? "toy" : item.is_fictional ? "fictional" : "",
  } : null;
  const openInfo = (el) => {
    setTilt(false);
    setOpen({ rect: el.getBoundingClientRect() });
  };

  if (deleted) return null;

  return (
    <>
    <div
      data-testid={`feed-card-${item.id}`}
      role="button"
      tabIndex={0}
      onClick={(e) => openInfo(e.currentTarget)}
      onKeyDown={(e) => {
        // Only the card itself opens; Enter/Space on its buttons (reactions, links) work normally.
        if (e.target !== e.currentTarget) return;
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openInfo(e.currentTarget);
        }
      }}
      className={`card-cozy flex h-80 cursor-pointer flex-col overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1 ${
        tilt ? "animate-hint-tilt-flat" : ""
      }`}
    >

          <div className="relative aspect-video overflow-hidden bg-muted">
            <img
              key={mode}
              src={img}
              alt={`${item.make} ${item.model}`}
              data-testid={`feed-image-${item.id}`}
              className={`h-full w-full object-cover ${flipCls}`}
            />
            {mode === "sprite" && hasSprite && <SpriteVignette testid={`feed-vignette-${item.id}`} />}
            {hasSprite && (
              <div className="absolute left-2 top-2">
                <CardMediaToggle mode={mode} setMode={setMode} testid={`feed-toggle-${item.id}`} />
              </div>
            )}
          </div>
          <div className="flex flex-1 flex-col gap-2 p-3">
            <div className="flex flex-col gap-1">
              <p className="font-fredoka text-base font-semibold text-foreground">
                {item.make} <span className="text-primary">{item.model}</span>
              </p>
              <p className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground"><TypeLine item={item} /></p>
            </div>
            {(rarity || item.is_toy || item.is_fictional || spotlight?.rarest || spotlight?.top_liked) && (
              <div className="flex flex-wrap items-center gap-1.5" data-testid={`feed-pills-${item.id}`}>
                {rarity && <RarityBadge rarity={rarity} size="sm" testid={`feed-rarity-${item.id}`} />}
                <KindPills item={item} testid={`feed-kind-${item.id}`} />
                {(spotlight?.rarest || spotlight?.top_liked) && (
                  <SpotlightPills
                    rarest={spotlight?.rarest}
                    topLiked={spotlight?.rarest ? false : spotlight?.top_liked}
                    rarestRank={spotlight?.rarest_rank}
                    lovedRank={spotlight?.loved_rank}
                    testidPrefix={`feed-${item.id}`}
                    onNavigate={onSpotlightNavigate}
                  />
                )}
              </div>
            )}
            <div className="mt-auto flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2">
              <CardCredit userId={item.user_id} name={item.user_name} picture={item.user_picture}
                frame={item.user_avatar_frame} testid={`feed-credit-${item.id}`} />
              <div className="flex items-center gap-2">
                <CommentCount count={item.comment_count} targetType="vehicle" targetId={item.id} testid={`feed-comments-${item.id}`} />
                <ReactionBar
                  targetType="vehicle"
                  targetId={item.id}
                  counts={item.reactions}
                  myReaction={item.my_reaction}
                  ownerId={item.user_id}
                  testidPrefix={`feed-${item.id}`}
                />
              </div>
            </div>
          </div>
    </div>
    {open && (
      <CommunityVehicleInfo
        item={item}
        spotlight={spotlight}
        originRect={open.rect}
        focusComments={focusComments}
        onClose={() => setOpen(null)}
        onDeleted={() => { setOpen(null); setDeleted(true); }}
        onChange={(patch) => setItem((r) => ({ ...r, ...patch }))}
      />
    )}
    </>
  );
}
