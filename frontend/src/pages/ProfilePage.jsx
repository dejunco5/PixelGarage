import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, User, ScanLine, Layers, Car, Award, RotateCcw } from "lucide-react";
import api from "@/lib/api";
import BadgeCard from "@/components/BadgeCard";
import { useAuth } from "@/context/AuthContext";

function StatTile({ icon: Icon, label, value }) {
  return (
    <div className="flex flex-col gap-2 border border-cyan-400/20 bg-[#0b0c10] p-5">
      <Icon className="h-5 w-5 text-cyan-400" />
      <span className="font-display text-3xl font-black tracking-tighter text-white">
        {value}
      </span>
      <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-[#4A5568]">
        {label}
      </span>
    </div>
  );
}

export default function ProfilePage() {
  const [data, setData] = useState(null);
  const { setUser } = useAuth();
  const navigate = useNavigate();

  const load = useCallback(async () => {
    setData(null);
    try {
      const res = await api.get("/profile");
      setData(res.data);
    } catch (err) {
      if (err.response?.status === 401) {
        // Session expired — send back to login instead of a dead-end error.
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
        <Loader2 className="h-8 w-8 animate-spin text-cyan-400" />
      </div>
    );
  }
  if (data === false) {
    return (
      <div
        data-testid="profile-error"
        className="flex flex-col items-center gap-4 border border-[#FF3333]/30 bg-[#0b0c10] p-16 text-center"
      >
        <p className="font-display text-xl font-bold tracking-tight text-white">
          COULDN'T LOAD PROFILE
        </p>
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#4A5568]">
          Network hiccup — please try again
        </p>
        <button
          data-testid="profile-retry"
          onClick={load}
          className="mt-2 flex items-center gap-2 border border-cyan-400 px-6 py-3 font-mono text-xs font-bold uppercase tracking-[0.15em] text-cyan-400 transition-colors duration-150 hover:bg-cyan-400 hover:text-black"
        >
          <RotateCcw className="h-4 w-4" /> Retry
        </button>
      </div>
    );
  }

  const { user, stats, badges } = data;

  return (
    <div data-testid="profile-page">
      {/* Identity */}
      <div className="mb-10 flex items-center gap-5">
        {user.picture ? (
          <img
            src={user.picture}
            alt="avatar"
            className="h-16 w-16 border border-cyan-400/40 object-cover"
          />
        ) : (
          <div className="flex h-16 w-16 items-center justify-center border border-cyan-400/40 bg-[#0b0c10]">
            <User className="h-8 w-8 text-cyan-400" />
          </div>
        )}
        <div>
          <p className="mb-1 font-mono text-xs uppercase tracking-[0.3em]" style={{ color: "#ff00ff" }}>
            // driver profile
          </p>
          <h1 data-testid="profile-name" className="font-display text-3xl font-black tracking-tighter sm:text-4xl">
            {user.name || "Driver"}
          </h1>
          <p className="font-mono text-xs text-[#A0AAB2]">{user.email}</p>
        </div>
      </div>

      {/* Stats */}
      <div className="mb-12 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatTile icon={ScanLine} label="Total Scans" value={stats.total_scans} />
        <StatTile icon={Car} label="Unique Makes" value={stats.unique_makes} />
        <StatTile icon={Layers} label="Unique Models" value={stats.unique_models} />
        <StatTile
          icon={Award}
          label="Badges"
          value={`${stats.badges_earned}/${stats.badges_total}`}
        />
      </div>

      {/* Badges */}
      <div className="mb-6 flex items-center gap-3">
        <Award className="h-5 w-5 text-cyan-400" />
        <h2 className="font-display text-2xl font-bold tracking-tight sm:text-3xl">
          BADGE VAULT
        </h2>
      </div>
      <div
        data-testid="badge-grid"
        className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4"
      >
        {badges.map((b) => (
          <BadgeCard key={b.id} badge={b} />
        ))}
      </div>
    </div>
  );
}
