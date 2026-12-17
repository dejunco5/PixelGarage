import { useState, useEffect } from "react";
import { toast } from "sonner";
import { Bell } from "lucide-react";
import { Switch } from "@/components/ui/switch";
import { SettingsTile } from "@/components/SettingsDisclosure";
import {
  pushSupported,
  isPushSubscribed,
  enablePush,
  disablePush,
  pushPermission,
} from "@/lib/push";

export default function PushToggle() {
  const supported = pushSupported();
  const [on, setOn] = useState(false);
  const [busy, setBusy] = useState(false);
  const [denied, setDenied] = useState(false);

  useEffect(() => {
    if (!supported) return;
    setDenied(pushPermission() === "denied");
    isPushSubscribed()
      .then(setOn)
      .catch(() => {});
  }, [supported]);

  const toggle = async (v) => {
    if (busy) return;
    setBusy(true);
    try {
      if (v) {
        await enablePush();
        setOn(true);
        setDenied(false);
        toast.success("Push notifications enabled on this device");
      } else {
        await disablePush();
        setOn(false);
        toast.success("Push notifications turned off");
      }
    } catch (e) {
      if (e?.message === "denied") {
        setDenied(true);
        toast.error("Notifications are blocked — enable them in your browser settings.");
      } else if (e?.message === "unsupported") {
        toast.error("Your browser doesn't support push notifications.");
      } else {
        toast.error("Couldn't update push notifications. Please try again.");
      }
    } finally {
      setBusy(false);
    }
  };

  const desc = !supported
    ? "This browser doesn't support push notifications."
    : denied
    ? "Blocked in your browser settings. Allow notifications for this site to turn them on."
    : "Get alerts on this device even when Art Garage is closed. Applies to this device only.";

  return (
    <SettingsTile testId="push-toggle-card" Icon={Bell} title="Push notifications" desc={desc}>
      <Switch
        data-testid="setting-push-enabled"
        checked={on}
        disabled={!supported || busy || denied}
        onCheckedChange={toggle}
      />
    </SettingsTile>
  );
}
