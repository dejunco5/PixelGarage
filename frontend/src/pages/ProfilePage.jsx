import { useState, useEffect, useCallback } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Loader2, User, ScanLine, Layers, Car, Award, RotateCcw, Pencil, MapPin, Star, Shapes, Route as RouteIcon, Gauge, Target, Flame, Crown, ShieldCheck } from "lucide-react";
import api from "@/lib/api";
import BadgeVault from "@/components/BadgeVault";
import ProfileEditor from "@/components/ProfileEditor";
import ProfileStandings from "@/components/ProfileStandings";
import SignUpNudge from "@/components/SignUpNudge";
import { useAuth } from "@/context/AuthContext";
import { getNewBadgeIds, clearNewBadgeIds } from "@/lib/badges";
import { formatDistance } from "@/lib/routeUtils";
import { caughtTypeCount, VEHICLE_TYPE_COUNT } from "@/lib/vehicleTypes";

function StatTile({ icon: Icon, label, value, onClick, testid, badgeCount = 0, hero = false }) {
  const Wrapper = onClick ? "button" : "div";
  return (
    <Wrapper
      onClick={onClick}
      data-testid={testid}
      className={`card-cozy relative flex flex-col gap-2 text-left ${hero ? "p-6" : "p-4"} ${
        onClick ? "cursor-pointer transition-transform duration-150 hover:-translate-y-1" : ""
      }`}
    >
      {badgeCount > 0 && (
        <span
          data-testid="badges-new-indicator"
          className="absolute -right-2 -top-2 flex h-6 min-w-6 items-center justify-center rounded-full border-2 border-background bg-primary px-1.5 font-fredoka text-xs font-bold text-primary-foreground shadow-md"
        >
          {badgeCount} new
        </span>
      )}
      <span className={`flex items-center justify-center rounded-xl bg-primary/15 text-primary ${hero ? "h-11 w-11" : "h-9 w-9"}`}>
        <Icon className={hero ? "h-6 w-6" : "h-5 w-5"} />
      </span>
      <span className={`font-fredoka font-bold tracking-tight text-foreground ${hero ? "text-4xl" : "text-2xl"}`}>
        {value}
      </span>
      <span className="flex items-center gap-1 font-vt323 text-base uppercase tracking-wider text-muted-foreground">
        {label}
        {onClick && <span className="text-primary">›</span>}
      </span>
    </Wrapper>
  );
}

export default function ProfilePage() {
  const [data, setData] = useState(null);
  const [typeCounts, setTypeCounts] = useState({});
  const [editing, setEditing] = useState(false);
  const [vaultOpen, setVaultOpen] = useState(false);
  const [newBadgeCount, setNewBadgeCount] = useState(getNewBadgeIds().length);
  const [recentIds, setRecentIds] = useState([]);
  const [focusBadge, setFocusBadge] = useState(null);
  const { user: authUser, setUser } = useAuth();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  // Deep-link from a "Badge unlocked" notification: open the vault focused on
  // that badge, then strip the param so re-opening doesn't re-focus. Re-runs when
  // the ?badge= param changes so it works even when already on the profile page.
  const badgeParam = searchParams.get("badge");
  useEffect(() => {
    if (!badgeParam) return;
    setFocusBadge(badgeParam);
    setRecentIds(getNewBadgeIds());
    setVaultOpen(true);
    searchParams.delete("badge");
    setSearchParams(searchParams, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [badgeParam]);

  const openVault = () => {
    setRecentIds(getNewBadgeIds());
    clearNewBadgeIds();
    setNewBadgeCount(0);
    setVaultOpen(true);
  };

  const load = useCallback(async () => {
    setData(null);
    try {
      const res = await api.get("/profile");
      setData(res.data);
    } catch (err) {
      if (err.response?.status === 401) {
        setUser(false);
        navigate("/login", { replace: true });
        return;
      }
      setData(false);
    }
  }, [navigate, setUser]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    api
      .get("/garage/type-counts")
      .then(({ data }) => setTypeCounts(data.counts || {}))
      .catch(() => setTypeCounts({}));
  }, []);

  if (data === null) {
    return (
      <div className="flex justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }
  if (data === false) {
    return (
      <div
        data-testid="profile-error"
        className="card-cozy flex flex-col items-center gap-4 p-16 text-center"
      >
        <p className="font-fredoka text-xl font-semibold text-foreground">
          Couldn't load profile
        </p>
        <p className="font-nunito text-sm text-muted-foreground">
          Network hiccup — please try again
        </p>
        <button
          data-testid="profile-retry"
          onClick={load}
          className="btn-primary-cozy mt-2 flex items-center gap-2 px-6 py-3"
        >
          <RotateCcw className="h-4 w-4" /> Retry
        </button>
      </div>
    );
  }

  const { user, stats, badges } = data;

  return (
    <div data-testid="profile-page">
      <div className="mb-10 flex items-start gap-5">
        {user.picture ? (
          <img
            src={user.picture}
            alt="avatar"
            className="h-16 w-16 rounded-full object-cover"
          />
        ) : (
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/15">
            <User className="h-8 w-8 text-primary" />
          </div>
        )}
        <div className="flex-1">
          <p className="mb-1 font-vt323 text-lg uppercase tracking-widest text-secondary">
            driver profile
          </p>
          <h1
            data-testid="profile-name"
            className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl"
          >
            {user.name || "Driver"}
          </h1>
          {(authUser?.is_admin || authUser?.is_pro) && (
            <div className="mt-1.5 flex flex-wrap gap-2">
              {authUser?.is_admin && (
                <span data-testid="profile-admin-badge" className="inline-flex items-center gap-1 rounded-full border-2 border-secondary/50 bg-secondary/10 px-2.5 py-1 font-fredoka text-xs font-bold text-secondary">
                  <ShieldCheck className="h-3.5 w-3.5" /> Admin
                </span>
              )}
              {authUser?.is_pro && (
                <span data-testid="profile-pro-badge" className="inline-flex items-center gap-1 rounded-full border-2 border-primary/50 bg-primary/10 px-2.5 py-1 font-fredoka text-xs font-bold text-primary">
                  <Crown className="h-3.5 w-3.5" /> Pro
                </span>
              )}
            </div>
          )}
          <p className="font-nunito text-sm text-muted-foreground">{user.email}</p>
          {user.bio && (
            <p data-testid="profile-bio" className="mt-2 max-w-xl font-nunito text-sm text-foreground">
              {user.bio}
            </p>
          )}
          <div className="mt-3 flex flex-wrap gap-2">
            {user.dream_car?.make && (
              <span data-testid="profile-dream-car" className="chip">
                <Star className="h-3 w-3" /> Dream car: {user.dream_car.make}
                {user.dream_car.model ? ` ${user.dream_car.model}` : ""}
              </span>
            )}
            {user.home_location?.name && (
              <span data-testid="profile-home" className="chip">
                <MapPin className="h-3 w-3" /> Garage Location: {user.home_location.name}
              </span>
            )}
          </div>
        </div>
        <button
          data-testid="edit-profile-btn"
          onClick={() => setEditing(true)}
          disabled={authUser?.is_guest}
          title={authUser?.is_guest ? "Available after signing up" : undefined}
          className="btn-ghost-cozy flex items-center gap-2 px-4 py-2.5 disabled:pointer-events-none disabled:opacity-50"
        >
          <Pencil className="h-4 w-4" /> Edit
        </button>
      </div>

      {authUser?.is_guest && (
        <SignUpNudge
          testid="profile-nudge"
          className="mb-6"
          message="This is a sample demo profile. Create a free account to build your own — customize your name, avatar, dream car, and show off the vehicles you've collected."
        />
      )}

      <ProfileEditor
        open={editing}
        onOpenChange={setEditing}
        user={user}
        onSaved={load}
      />

      {/* Hero stats — the three headline numbers */}
      <div className="mb-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatTile hero icon={ScanLine} label="Total Scans" value={stats.total_scans} />
        <StatTile hero testid="routes-logged-tile" icon={RouteIcon} label="Routes Logged" value={stats.routes_logged ?? 0} />
        <StatTile
          hero
          testid="badges-stat-tile"
          icon={Award}
          label="Badges"
          value={`${stats.badges_earned}/${stats.badges_total}`}
          onClick={openVault}
          badgeCount={newBadgeCount}
        />
      </div>

      {/* Secondary stats */}
      <p className="mb-3 px-1 font-vt323 text-lg uppercase tracking-widest text-secondary">
        The details
      </p>
      <div className="mb-12 grid grid-cols-2 gap-3 sm:grid-cols-3">
        <StatTile icon={Car} label="Unique Makes" value={stats.unique_makes} />
        <StatTile icon={Layers} label="Unique Models" value={stats.unique_models} />
        <StatTile
          testid="vehicle-types-tile"
          icon={Shapes}
          label="Types Collected"
          value={`${caughtTypeCount(typeCounts)}/${VEHICLE_TYPE_COUNT}`}
          onClick={() => navigate("/garage?tab=types")}
        />
        <StatTile testid="distance-tile" icon={Gauge} label="Distance Driven" value={formatDistance(stats.distance_km || 0)} />
        <StatTile testid="quests-done-tile" icon={Target} label="Quests Done" value={stats.quests_completed ?? 0} />
        <StatTile testid="quest-streak-tile" icon={Flame} label="Quest Streak" value={`${stats.quest_streak ?? 0}d`} />
      </div>

      {!authUser?.is_guest && authUser?.user_id && (
        <ProfileStandings userId={authUser.user_id} isSelf />
      )}

      <BadgeVault open={vaultOpen} onOpenChange={setVaultOpen} badges={badges} recentIds={recentIds} focusId={focusBadge} />
    </div>
  );
}
