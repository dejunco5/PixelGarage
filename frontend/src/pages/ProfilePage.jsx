import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, User, ScanLine, Layers, Car, Award, RotateCcw, Pencil, MapPin, Star } from "lucide-react";
import api from "@/lib/api";
import BadgeCard from "@/components/BadgeCard";
import ProfileEditor from "@/components/ProfileEditor";
import { useAuth } from "@/context/AuthContext";

function StatTile({ icon: Icon, label, value }) {
  return (
    <div className="card-cozy flex flex-col gap-2 p-5">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/15 text-primary">
        <Icon className="h-5 w-5" />
      </span>
      <span className="font-fredoka text-3xl font-bold tracking-tight text-foreground">
        {value}
      </span>
      <span className="font-vt323 text-base uppercase tracking-wider text-muted-foreground">
        {label}
      </span>
    </div>
  );
}

export default function ProfilePage() {
  const [data, setData] = useState(null);
  const [editing, setEditing] = useState(false);
  const { setUser } = useAuth();
  const navigate = useNavigate();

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
            className="h-16 w-16 rounded-2xl border-2 border-border object-cover"
          />
        ) : (
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl border-2 border-border bg-muted">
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
                <MapPin className="h-3 w-3" /> {user.home_location.name}
              </span>
            )}
          </div>
        </div>
        <button
          data-testid="edit-profile-btn"
          onClick={() => setEditing(true)}
          className="btn-ghost-cozy flex items-center gap-2 px-4 py-2.5"
        >
          <Pencil className="h-4 w-4" /> Edit
        </button>
      </div>

      <ProfileEditor
        open={editing}
        onOpenChange={setEditing}
        user={user}
        onSaved={load}
      />

      <div className="mb-12 grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatTile icon={ScanLine} label="Total Scans" value={stats.total_scans} />
        <StatTile icon={Car} label="Unique Makes" value={stats.unique_makes} />
        <StatTile icon={Layers} label="Unique Models" value={stats.unique_models} />
        <StatTile
          icon={Award}
          label="Badges"
          value={`${stats.badges_earned}/${stats.badges_total}`}
        />
      </div>

      <div className="mb-6 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Award className="h-5 w-5" />
        </span>
        <h2 className="font-fredoka text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
          Badge Vault
        </h2>
      </div>
      <div
        data-testid="badge-grid"
        className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4"
      >
        {badges.map((b) => (
          <BadgeCard key={b.id} badge={b} />
        ))}
      </div>
    </div>
  );
}
