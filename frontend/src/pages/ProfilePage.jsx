import { useState, useEffect } from "react";
import { Loader2, User, ScanLine, Layers, Car, Award } from "lucide-react";
import api from "@/lib/api";
import BadgeCard from "@/components/BadgeCard";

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

  useEffect(() => {
    api
      .get("/profile")
      .then(({ data }) => setData(data))
      .catch(() => setData(false));
  }, []);

  if (data === null) {
    return (
      <div className="flex justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-cyan-400" />
      </div>
    );
  }
  if (data === false) {
    return (
      <p className="font-mono text-sm text-[#FF3333]">Failed to load profile.</p>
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
