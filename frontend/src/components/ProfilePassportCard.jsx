import { useNavigate } from "react-router-dom";
import { Stamp } from "lucide-react";
import { DiscoverSection } from "@/components/DiscoverBlocks";
import { PassportStamp } from "@/components/PassportStamp";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";

const plural = (n, one, many) => `${n.toLocaleString()} ${n === 1 ? one : many}`;

// Profile Passport card (Phase 27, REQ-339): stamps, countries and continents with the 3 latest stamps.
// Hidden when empty; private members' public profiles never include it (the server returns early).
export default function ProfilePassportCard({ passport, isSelf = false, className = "" }) {
  const navigate = useNavigate();
  const { openLandmark } = useLandmarkDrawer();
  if (!passport?.stamps) return null;
  return (
    <div className={className}>
      <DiscoverSection icon={Stamp} title="Passport" kicker="passport" testid="profile-passport">
        <div className="card-cozy p-5">
          <p data-testid="profile-passport-totals" className="font-data text-body text-muted-foreground">
            {plural(passport.stamps, "stamp", "stamps")} · {plural(passport.countries, "country", "countries")} · {plural(passport.continents, "continent", "continents")}
          </p>
          <div className="mt-4 grid grid-cols-3 gap-3 sm:max-w-md">
            {passport.latest.map((s) => (
              s.removed ? (
                <div key={s.landmark_id} className="p-1" data-testid={`profile-passport-stamp-${s.landmark_id}`}>
                  <PassportStamp stamp={s} testid={`profile-passport-stamp-inner-${s.landmark_id}`} />
                </div>
              ) : (
                <button key={s.landmark_id} type="button" onClick={() => openLandmark(s.landmark_id)} className="tap-surface rounded-2xl p-1"
                  data-testid={`profile-passport-stamp-${s.landmark_id}`}>
                  <PassportStamp stamp={s} />
                </button>
              )
            ))}
          </div>
          {isSelf && (
            <button type="button" data-testid="profile-passport-open" onClick={() => navigate("/garage?tab=landmarks")} className="btn-ghost-cozy btn-sm mt-4">
              <Stamp className="icon-sm" /> Open your passport
            </button>
          )}
        </div>
      </DiscoverSection>
    </div>
  );
}
