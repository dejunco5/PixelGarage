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
import ProfilePassportCard from "@/components/ProfilePassportCard";
import ShareMenu from "@/components/ShareMenu";
import { useAuth } from "@/context/AuthContext";
import { getNewBadgeIds, clearNewBadgeIds } from "@/lib/badges";
import { formatDistance } from "@/lib/routeUtils";
import { caughtTypeCount, VEHICLE_TYPE_COUNT } from "@/lib/vehicleTypes";
import { StatBox } from "@/components/StatBox";
import { SHARE_BTN } from "@/lib/shareButton";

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
          <User className="icon-art text-accent" />
          <p className="font-fredoka text-section font-semibold text-foreground">
            Build your own profile
          </p>
          <p className="max-w-xs font-nunito text-body text-muted-foreground">
            Create a free account to start your garage, earn badges and show off your finds.
          </p>
          <Link
            to="/login?mode=register"
            data-testid="profile-guest-signup"
            className="btn-primary-cozy btn-md mt-2"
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
        <p className="font-fredoka text-section font-semibold text-foreground">
          Couldn't load profile
        </p>
        <p className="font-nunito text-body text-muted-foreground">
          Network hiccup — please try again
        </p>
        <button
          data-testid="profile-retry"
          onClick={load}
          className="btn-primary-cozy btn-md mt-2"
        >
          <RotateCcw className="icon-md" /> Retry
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
          message="This is a read-only demo profile. Create a free account to build your own — customise your name, avatar, dream ride, and show off the vehicles you've collected."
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
        <StatBox className="p-6" testid="total-captures-tile" icon={ScanLine} label="Total Captures" value={stats.total_captures} />
        <StatBox className="p-6" testid="routes-logged-tile" icon={RouteIcon} label="Routes Driven" value={stats.routes_logged ?? 0} />
        <StatBox
          className="p-6"
          testid="badges-stat-tile"
          icon={Award}
          label="Badges"
          value={`${stats.badges_earned}/${stats.badges_total}`}
          onClick={openVault}
        >
          {newBadgeCount > 0 && (
            <span data-testid="badges-new-indicator" className="absolute -right-2 -top-2 flex h-6 min-w-6 items-center justify-center rounded-full border-2 border-background bg-accent px-1.5 font-fredoka text-detail font-bold text-accent-foreground shadow-md">{newBadgeCount} new</span>
          )}
        </StatBox>
      </div>

      {/* Secondary stats */}
      <p className="mb-3 px-1 font-data text-body text-muted-foreground">
        The details
      </p>
      <div className="mb-12 grid grid-cols-2 gap-3 sm:grid-cols-3">
        <StatBox icon={Car} label="Unique Makes" value={stats.unique_makes} />
        <StatBox icon={Layers} label="Unique Models" value={stats.unique_models} />
        <StatBox
          testid="vehicle-types-tile"
          icon={Shapes}
          label="Types Collected"
          value={`${caughtTypeCount(typeCounts)}/${VEHICLE_TYPE_COUNT}`}
          onClick={() => navigate("/garage?tab=types")}
        />
        <StatBox testid="distance-tile" icon={Gauge} label="Distance Driven" value={formatDistance(stats.distance_km || 0)} />
        <StatBox testid="spotting-streak-tile" icon={ScanLine} label="Spotting Streak" value={`${stats.spotting_streak ?? 0}d`} sub={`Best: ${stats.spotting_streak_best ?? 0} ${(stats.spotting_streak_best ?? 0) === 1 ? "day" : "days"}`} />
        <StatBox testid="quest-streak-tile" icon={Flame} label="Quest Streak" value={`${stats.quest_streak ?? 0}d`} sub={`Best: ${stats.quest_streak_best ?? 0} ${(stats.quest_streak_best ?? 0) === 1 ? "day" : "days"}`} />
        <StatBox testid="quests-done-tile" icon={Target} label="Quests Done" value={stats.quests_completed ?? 0} />
      </div>

      <ProfileRarestFinds vehicles={rarest_vehicles} className="mb-12" />
      <ProfilePassportCard passport={data.passport} isSelf className="mb-12" />

      {!authUser?.is_guest && authUser?.user_id && (
        <ProfileStandings userId={authUser.user_id} isSelf />
      )}

      <BadgeVault open={vaultOpen} onOpenChange={setVaultOpen} badges={badges} recentIds={recentIds} focusId={focusBadge} />
    </div>
  );
}
