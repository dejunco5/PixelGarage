import { useCallback, useState } from "react";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";

// The viewer's location for "Nearest me" sorts: GPS -> saved home -> gentle toast. Gated by the location setting.
export default function useMyLocation() {
  const { user } = useAuth();
  const { settings } = useSettings();
  const [me, setMe] = useState(null);
  const acquireLocation = useCallback(() => new Promise((resolve) => {
    if (me) return resolve(me);
    if (!settings.locationEnabled) {
      toast.info("Turn on location features in Settings to sort by distance.");
      return resolve(null);
    }
    const fallbackHome = () => {
      const h = user?.home_location;
      if (h && h.lat != null && h.lng != null) {
        const m = { lat: h.lat, lng: h.lng };
        setMe(m);
        toast.info("Using your saved home location.");
        resolve(m);
      } else {
        toast.error("Location unavailable — allow location access, or set a home location on your profile.");
        resolve(null);
      }
    };
    if (!navigator.geolocation) return fallbackHome();
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const m = { lat: pos.coords.latitude, lng: pos.coords.longitude };
        setMe(m);
        resolve(m);
      },
      fallbackHome,
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 },
    );
  }), [me, settings.locationEnabled, user]);
  return { me, acquireLocation };
}
