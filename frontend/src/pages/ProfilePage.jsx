import { useState, useEffect, useCallback } from "react";
import { useNavigate, useSearchParams, Link } from "react-router-dom";
import { User, ScanLine, Layers, Car, Award, RotateCcw, Shapes, Route as RouteIcon, Gauge, Target, Flame } from "lucide-react";
import api from "@/lib/api";
import BadgeVault from "@/components/BadgeVault";
import { SkeletonProfile } from "@/components/Skeleton";
import LevelProgress from "@/components/LevelProgress";
import ProfileEditor from "@/components/ProfileEditor";
import ProfileStandings from "@/components/ProfileStandings";
import SignUpNudge from "@/components/SignUpNudge";
import LicenseCard from "@/components/LicenseCard";
import ProfileRarestFinds from "@/components/ProfileRarestFinds";
import ShareMenu from "@/components/ShareMenu";
import { useAuth } from "@/context/AuthContext";
import { getNewBadgeIds, clearNewBadgeIds } from "@/lib/badges";
import { formatDistance } from "@/lib/routeUtils";
import { caughtTypeCount, VEHICLE_TYPE_COUNT } from "@/lib/vehicleTypes";
import { SHARE_BTN } from "@/lib/shareButton";

function StatTile({ icon: Icon, label, value, sub, onClick, testid, badgeCount = 0, hero = false }) {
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
      <span className="flex items-center gap-1 font-vt323 text-[14px] uppercase tracking-wider text-muted-foreground">
        {label}
        {onClick && <span className="text-primary">›</span>}
      </span>
      {sub && <span data-testid={testid ? `${testid}-sub` : undefined} className="font-nunito text-xs text-muted-foreground">{sub}</span>}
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
  const { user: authUser } = useAuth();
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
    } catch {
      setData(false);
    }
  }, []);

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
    return <SkeletonProfile />;
  }
  if (data === false) {
    if (authUser?.is_guest) {
      return (
        <div
          data-testid="profile-guest-nudge"
          className="card-cozy flex flex-col items-center gap-4 p-16 text-center"
        >
          <User className="h-10 w-10 text-primary" />
          <p className="font-fredoka text-xl font-semibold text-foreground">
            Build your own profile
          </p>
          <p className="max-w-xs font-nunito text-sm text-muted-foreground">
            Create a free account to start your garage, earn badges and show off your scans.
          </p>
          <Link
            to="/login?mode=register"
            data-testid="profile-guest-signup"
            className="btn-primary-cozy mt-2 flex items-center gap-2 px-6 py-3"
          >
            Create your free account
          </Link>
        </div>
      );
    }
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

  const { user, stats, badges, level, rarest_vehicles } = data;

  return (
    <div data-testid="profile-page">
      {!authUser?.is_guest && (
        <div className="mb-4 flex justify-end">
          <ShareMenu
            testid="profile-share-btn"
            menuTestid="profile-share-menu"
            label="Share my profile"
            url={`${window.location.origin}/u/${user.user_id}`}
            title={`${user.name} · Art Garage`}
            text="Check out my garage on Art Garage!"
            className={SHARE_BTN}
          />
        </div>
      )}
      <div className="mb-8">
        <LicenseCard
          testidPrefix="profile"
          name={user.name}
          picture={user.picture}
          statusUser={authUser}
          frame={user.avatar_frame}
          bio={user.bio}
          dreamCar={user.dream_car}
          dreamRide={user.dream_ride}
          location={user.home_location?.name}
          userId={user.user_id}
          issued={user.created_at}
          stats={[
            { label: "Vehicles", value: stats.total_scans },
            { label: "Routes", value: stats.routes_logged },
            { label: "Badges", value: stats.badges_earned },
          ]}
          onEdit={() => setEditing(true)}
          editDisabled={authUser?.is_guest}
          editTitle={authUser?.is_guest ? "Available after signing up" : undefined}
        />
      </div>

      {level && (
        <div className="mb-8">
          <LevelProgress level={level} />
        </div>
      )}

      {authUser?.is_guest && (
        <SignUpNudge
          testid="profile-nudge"
          className="mb-6"
          message="This is a read-only demo profile. Create a free account to build your own — customize your name, avatar, dream ride, and show off the vehicles you've collected."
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
        <StatTile hero testid="total-captures-tile" icon={ScanLine} label="Total Captures" value={stats.total_captures} />
        <StatTile hero testid="routes-logged-tile" icon={RouteIcon} label="Routes Driven" value={stats.routes_logged ?? 0} />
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
        <StatTile testid="spotting-streak-tile" icon={ScanLine} label="Spotting Streak" value={`${stats.spotting_streak ?? 0}d`} sub={`Best: ${stats.spotting_streak_best ?? 0} ${(stats.spotting_streak_best ?? 0) === 1 ? "day" : "days"}`} />
        <StatTile testid="quest-streak-tile" icon={Flame} label="Quest Streak" value={`${stats.quest_streak ?? 0}d`} sub={`Best: ${stats.quest_streak_best ?? 0} ${(stats.quest_streak_best ?? 0) === 1 ? "day" : "days"}`} />
        <StatTile testid="quests-done-tile" icon={Target} label="Quests Done" value={stats.quests_completed ?? 0} />
      </div>

      <ProfileRarestFinds vehicles={rarest_vehicles} className="mb-12" />

      {!authUser?.is_guest && authUser?.user_id && (
        <ProfileStandings userId={authUser.user_id} isSelf />
      )}

      <BadgeVault open={vaultOpen} onOpenChange={setVaultOpen} badges={badges} recentIds={recentIds} focusId={focusBadge} />
    </div>
  );
}
