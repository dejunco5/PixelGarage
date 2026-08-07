import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Gem, Heart, Layers, Compass, Shapes, Sticker, Target, Award, Loader2, Trophy } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { formatDistance } from "@/lib/routeUtils";
import { SkeletonRows } from "@/components/Skeleton";

const LB_META = [
  { id: "collectors", label: "Collectors", Icon: Layers, unit: "rides", singular: "ride" },
  { id: "explorers", label: "Explorers", Icon: Compass, distance: true },
  { id: "diverse", label: "Most Diverse", Icon: Shapes, unit: "makes", singular: "make" },
  { id: "spotters", label: "Brand Spotters", Icon: Sticker, unit: "liveries", singular: "livery" },
  { id: "quests", label: "Questers", Icon: Target, unit: "quests", singular: "quest" },
  { id: "badges", label: "Badges", Icon: Award, unit: "badges", singular: "badge" },
];

function valueLabel(meta, value) {
  if (meta.distance) return formatDistance(value);
  const unit = value === 1 ? meta.singular || meta.unit : meta.unit;
  return `${value} ${unit}`;
}

export default function ProfileStandings({ userId, isSelf = true }) {
  const navigate = useNavigate();
  const [data, setData] = useState(null);

  useEffect(() => {
    if (!userId) return;
    setData(null);
    api
      .get(`/community/standings/${userId}`)
      .then(({ data }) => setData(data))
      .catch(() => setData({ spotlights: { rarest: [], loved: [] }, ranks: {} }));
  }, [userId]);

  const goTile = (id, kind) =>
    navigate(`/feed?view=discover&focusTile=${id}&focusKind=${kind}&t=${Date.now()}`);

  const rarest = data?.spotlights?.rarest || [];
  const loved = data?.spotlights?.loved || [];
  const ranks = data?.ranks || {};
  const spotlightCount = rarest.length + loved.length;
  const anyRank = LB_META.some((m) => ranks[m.id]?.rank);
  const who = isSelf ? "your" : "this driver's";
  const Who = isSelf ? "Your" : "This driver's";

  const SpotRow = ({ v, kind }) => (
    <button
      data-testid={`profile-spotlight-${kind}-${v.id}`}
      onClick={() => goTile(v.id, kind)}
      className="flex items-center gap-3 rounded-xl border-2 border-border bg-card p-2 text-left transition-transform duration-150 hover:-translate-y-0.5"
    >
      <img src={mediaUrl(v.sprite_image)} alt={v.label} className="h-12 w-16 shrink-0 rounded-lg object-cover" />
      <span className="min-w-0 flex-1">
        <span className="block truncate font-fredoka text-sm font-semibold text-foreground">{v.label}</span>
        <span className="flex items-center gap-1 font-vt323 text-sm uppercase tracking-wide text-primary">
          {kind === "rarest" ? (
            <><Gem className="h-3.5 w-3.5" /> Rarest{v.count != null ? ` · ${v.count <= 1 ? "only 1" : v.count} spotted` : ""}</>
          ) : (
            <><Heart className="h-3.5 w-3.5" /> Most loved{v.rank ? ` · #${v.rank}` : ""}</>
          )}
        </span>
      </span>
    </button>
  );

  return (
    <section data-testid="profile-standings" className="mb-12">
      <p className="mb-3 px-1 font-vt323 text-lg uppercase tracking-widest text-secondary">
        {Who} standings
      </p>

      {data === null ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <SkeletonRows count={3} />
          <SkeletonRows count={3} />
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {/* Spotlights */}
          <div data-testid="profile-spotlights" className="card-cozy p-5">
            <div className="mb-4 flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/15 text-primary">
                <Trophy className="h-4 w-4" />
              </span>
              <h3 className="font-fredoka text-lg font-bold text-foreground">Community spotlights</h3>
              {spotlightCount > 0 && (
                <span className="ml-auto rounded-full bg-primary/15 px-2 py-0.5 font-fredoka text-xs font-bold text-primary">
                  {spotlightCount}
                </span>
              )}
            </div>

            {spotlightCount === 0 ? (
              <p data-testid="profile-spotlights-empty" className="font-nunito text-sm text-muted-foreground">
                {isSelf
                  ? "None of your rides are in the spotlight yet — collect rare vehicles and earn hearts on the Community feed to break into Rarest Finds or Most Loved."
                  : "No rides in the community spotlight yet."}
              </p>
            ) : (
              <div className="flex flex-col gap-2">
                {rarest.map((v) => <SpotRow key={`r-${v.id}`} v={v} kind="rarest" />)}
                {loved.map((v) => <SpotRow key={`l-${v.id}`} v={v} kind="loved" />)}
              </div>
            )}
          </div>

          {/* Leaderboard ranks */}
          <div data-testid="profile-leaderboards" className="card-cozy p-5">
            <div className="mb-4 flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/15 text-primary">
                <Award className="h-4 w-4" />
              </span>
              <h3 className="font-fredoka text-lg font-bold text-foreground">Leaderboard ranks</h3>
            </div>
            {!anyRank && (
              <p data-testid="profile-leaderboards-empty" className="mb-3 font-nunito text-sm text-muted-foreground">
                {isSelf
                  ? "You're not ranked yet — collect rides, drive routes and complete quests to climb the boards."
                  : "Not ranked on any board yet."}
              </p>
            )}
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {LB_META.map((meta) => {
                const entry = ranks[meta.id];
                const ranked = entry && entry.rank;
                return (
                  <button
                    key={meta.id}
                    data-testid={`profile-lb-${meta.id}`}
                    onClick={() => navigate(`/feed?view=discover&panel=leaderboards&lb=${meta.id}&t=${Date.now()}`)}
                    className="flex flex-col gap-1 rounded-xl border-2 border-border bg-card p-3 text-left transition-transform duration-150 hover:-translate-y-0.5"
                  >
                    <span className="flex items-center gap-1.5 font-vt323 text-xs uppercase tracking-widest text-muted-foreground">
                      <meta.Icon className="h-3.5 w-3.5 text-primary" /> {meta.label}
                    </span>
                    {ranked ? (
                      <>
                        <span className="font-fredoka text-2xl font-bold leading-none text-foreground">#{entry.rank}</span>
                        <span className="truncate font-vt323 text-sm uppercase tracking-wide text-secondary">
                          {valueLabel(meta, entry.value)}
                        </span>
                      </>
                    ) : (
                      <>
                        <span className="font-fredoka text-lg font-bold leading-tight text-muted-foreground">Unranked</span>
                        <span className="font-vt323 text-sm">&nbsp;</span>
                      </>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
