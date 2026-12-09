import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Loader2, User, ArrowLeft,
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap, BatteryCharging, Compass,
  Flower, PartyPopper, Beer, Ghost, Clover, Sun, Gift, Moon, Palette, Globe,
  UserPlus, UserCheck, Users, TrendingUp, Lock,
} from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { SkeletonProfile } from "@/components/Skeleton";
import RarestFindCard from "@/components/RarestFindCard";
import { tierColor } from "@/lib/badges";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { refreshNotifications } from "@/lib/notifications";
import ProfileStandings from "@/components/ProfileStandings";
import LicenseCard from "@/components/LicenseCard";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";

const ICONS = {
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap, BatteryCharging, Compass,
  Flower, PartyPopper, Beer, Ghost, Clover, Sun, Gift, Moon, Palette, Globe,
};

function FollowList({ userId, kind, onClose, onNavigate }) {
  const [items, setItems] = useState(null);
  useEffect(() => {
    api
      .get(`/users/${userId}/${kind}`)
      .then(({ data }) => setItems(data))
      .catch(() => setItems([]));
  }, [userId, kind]);
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent data-testid="follow-list-dialog" className="max-w-sm border-2 border-border">
        <DialogHeader>
          <DialogTitle className="font-fredoka capitalize">{kind}</DialogTitle>
          <DialogDescription className="sr-only">
            List of {kind} for this driver
          </DialogDescription>
        </DialogHeader>
        <div className="max-h-[60vh] overflow-y-auto">
          {items === null ? (
            <div className="flex h-24 items-center justify-center">
              <Loader2 className="h-5 w-5 animate-spin text-primary" />
            </div>
          ) : items.length === 0 ? (
            <p className="py-8 text-center font-nunito text-sm text-muted-foreground">
              No one here yet.
            </p>
          ) : (
            <ul className="flex flex-col gap-1">
              {items.map((u) => (
                <li key={u.user_id}>
                  <button
                    data-testid={`follow-list-item-${u.user_id}`}
                    onClick={() => {
                      onClose();
                      onNavigate(u.user_id);
                    }}
                    className="flex w-full items-center gap-3 rounded-xl px-2 py-2 text-left transition-colors hover:bg-muted"
                  >
                    {u.picture ? (
                      <img src={mediaUrl(u.picture)} alt={u.name} className="h-9 w-9 rounded-full border-2 border-border object-cover" />
                    ) : (
                      <span className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-border bg-primary/15 font-fredoka text-sm font-bold text-primary">
                        {(u.name || "?").charAt(0).toUpperCase()}
                      </span>
                    )}
                    <span className="min-w-0 flex-1 truncate font-fredoka text-sm font-semibold text-foreground">
                      {u.name}
                      {u.is_me && <span className="text-muted-foreground"> (You)</span>}
                    </span>
                    {u.is_following && !u.is_me && (
                      <UserCheck className="h-4 w-4 shrink-0 text-primary" />
                    )}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

export default function PublicProfilePage() {
  const { userId } = useParams();
  const navigate = useNavigate();
  const { user: authUser } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const [data, setData] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [following, setFollowing] = useState(false);
  const [followers, setFollowers] = useState(0);
  const [followingCount, setFollowingCount] = useState(0);
  const [busy, setBusy] = useState(false);
  const [listKind, setListKind] = useState(null);

  const isSelf = authUser && authUser.user_id === userId;
  const isGuest = authUser?.is_guest;

  useEffect(() => {
    setData(null);
    setNotFound(false);
    api
      .get(`/users/${userId}/public`)
      .then(({ data }) => {
        setData(data);
        setFollowing(!!data.is_following);
        setFollowers(data.followers_count || 0);
        setFollowingCount(data.following_count || 0);
      })
      .catch(() => setNotFound(true));
  }, [userId]);

  const toggleFollow = async () => {
    if (busy) return;
    if (isGuest) {
      promptSignup("Create a free account to follow drivers.");
      return;
    }
    setBusy(true);
    const next = !following;
    setFollowing(next);
    setFollowers((n) => Math.max(0, n + (next ? 1 : -1)));
    try {
      await api.post(`/users/${userId}/${next ? "follow" : "unfollow"}`);
      if (next) toast.success(`Following ${data.name}`);
      refreshNotifications();
    } catch {
      setFollowing(!next);
      setFollowers((n) => Math.max(0, n + (next ? -1 : 1)));
      toast.error("Couldn't update follow. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  if (notFound) {
    return (
      <div data-testid="public-profile-notfound" className="py-20 text-center">
        <p className="font-fredoka text-xl font-semibold text-foreground">Driver not found</p>
        <button onClick={() => navigate(-1)} className="btn-ghost-cozy mt-4 px-5 py-2.5">
          Go back
        </button>
      </div>
    );
  }
  if (!data) {
    return <SkeletonProfile />;
  }

  if (data.is_private) {
    return (
      <div data-testid="public-profile-private">
        <button
          data-testid="public-back-btn"
          onClick={() => navigate(-1)}
          className="btn-ghost-cozy mb-6 flex items-center gap-2 px-4 py-2"
        >
          <ArrowLeft className="h-4 w-4" /> Back
        </button>
        <div className="card-cozy mx-auto max-w-md px-6 py-14 text-center">
          {data.picture ? (
            <img src={mediaUrl(data.picture)} alt="" className="mx-auto mb-4 h-20 w-20 rounded-full border-2 border-border object-cover" />
          ) : (
            <div className="mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-full border-2 border-border bg-muted">
              <User className="h-9 w-9 text-muted-foreground" />
            </div>
          )}
          <h1 className="font-fredoka text-2xl font-bold text-foreground">{data.name || "Driver"}</h1>
          <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-muted px-4 py-2 font-nunito text-sm font-semibold text-muted-foreground">
            <Lock className="h-4 w-4" /> This profile is private
          </div>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="public-profile-page">
      <button
        data-testid="public-back-btn"
        onClick={() => navigate(-1)}
        className="btn-ghost-cozy mb-6 flex items-center gap-2 px-4 py-2"
      >
        <ArrowLeft className="h-4 w-4" /> Back
      </button>

      <LicenseCard
        testidPrefix="public"
        name={data.name}
        picture={data.picture}
        statusUser={data}
        frame={data.avatar_frame}
        bio={data.bio}
        dreamCar={data.dream_car}
        dreamRide={data.dream_ride}
        location={data.home_location?.name}
        userId={data.user_id}
        issued={data.created_at}
        expires={null}
        stats={[
          { label: "Vehicles", value: data.total_collected },
          { label: "Routes", value: data.routes_logged ?? 0 },
          { label: "Badges", value: data.badges?.length ?? 0 },
        ]}
      />

      {/* Follow + social counts */}
      <div data-testid="follow-bar" className="mt-5 flex flex-wrap items-center justify-center gap-3">
        {data.level && (
          <span
            data-testid="public-level-pill"
            className="flex items-center gap-1.5 rounded-full border-2 border-primary/40 bg-primary/10 px-4 py-2 font-fredoka text-sm font-bold text-primary"
          >
            <TrendingUp className="h-4 w-4" />
            Lvl {data.level.level} · {data.level.title}
          </span>
        )}
        {!isSelf && (
          <button
            data-testid="follow-btn"
            onClick={toggleFollow}
            disabled={busy}
            className={`flex items-center gap-2 rounded-full border-2 border-b-4 px-5 py-2 font-fredoka text-sm font-bold transition-transform duration-150 active:translate-y-1 active:border-b-2 disabled:opacity-60 ${
              following
                ? "border-border bg-card text-foreground hover:bg-muted"
                : "border-primary bg-primary text-primary-foreground hover:opacity-90"
            }`}
          >
            {following ? <UserCheck className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />}
            {following ? "Following" : "Follow"}
          </button>
        )}
        <button
          data-testid="followers-count-btn"
          onClick={() => setListKind("followers")}
          className="flex items-center gap-1.5 rounded-full border-2 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-colors hover:bg-muted"
        >
          <Users className="h-4 w-4 text-primary" />
          <span data-testid="followers-count">{followers}</span>
          <span className="text-muted-foreground">Followers</span>
        </button>
        <button
          data-testid="following-count-btn"
          onClick={() => setListKind("following")}
          className="flex items-center gap-1.5 rounded-full border-2 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-colors hover:bg-muted"
        >
          <span data-testid="following-count">{followingCount}</span>
          <span className="text-muted-foreground">Following</span>
        </button>
      </div>

      {listKind && (
        <FollowList
          userId={userId}
          kind={listKind}
          onClose={() => setListKind(null)}
          onNavigate={(id) => navigate(`/u/${id}`)}
        />
      )}

      <div className="mt-10">
        <ProfileStandings userId={userId} isSelf={false} />
      </div>

      {data.rarest_vehicle && <RarestFindCard vehicle={data.rarest_vehicle} className="mt-10" />}

      {/* Owned rides (small sprites) */}
      {data.owned_vehicles?.length > 0 && (
        <div className="mt-10">
          <p className="mb-3 text-center font-vt323 text-lg uppercase tracking-widest text-muted-foreground">
            owned rides
          </p>
          <div
            data-testid="public-owned-row"
            className="grid grid-cols-3 gap-4 sm:grid-cols-5 md:grid-cols-6"
          >
            {data.owned_vehicles.map((v) => (
              <div
                key={v.id}
                data-testid={`public-owned-${v.id}`}
                className="flex flex-col items-center gap-1.5"
                title={`${v.make} ${v.model}`}
              >
                <div className="card-cozy aspect-square w-full overflow-hidden">
                  <img
                    src={mediaUrl(v.sprite_image || v.original_image)}
                    alt={`${v.make} ${v.model}`}
                    className="h-full w-full object-cover"
                  />
                </div>
                <span className="w-full truncate text-center font-vt323 text-[11px] uppercase leading-tight tracking-wider text-muted-foreground">
                  {v.make} {v.model}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Badges as a simple row */}
      <div className="mt-10">
        <p className="mb-3 text-center font-vt323 text-lg uppercase tracking-widest text-muted-foreground">
          badges
        </p>
        {data.badges.length === 0 ? (
          <p className="text-center font-nunito text-sm text-muted-foreground">
            No badges earned yet — plenty of road ahead.
          </p>
        ) : (
          <div
            data-testid="public-badges-row"
            className="flex flex-wrap items-start justify-center gap-5"
          >
            {data.badges.map((b) => {
              const Icon = ICONS[b.icon] || Sparkles;
              const color = tierColor(b.tier);
              return (
                <div
                  key={b.id}
                  data-testid={`public-badge-${b.id}`}
                  className="flex w-20 flex-col items-center gap-1.5 text-center"
                  title={b.description}
                >
                  <div
                    className="flex h-14 w-14 items-center justify-center rounded-full border-2"
                    style={{ borderColor: color, background: `${color}22`, color }}
                  >
                    <Icon className="h-7 w-7" />
                  </div>
                  <span className="font-vt323 text-[13px] uppercase leading-tight tracking-wider text-foreground">
                    {b.name}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
