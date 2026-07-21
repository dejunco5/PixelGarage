import { useState, useEffect } from "react";
import { toast } from "sonner";
import { BellRing } from "lucide-react";
import { Switch } from "@/components/ui/switch";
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
    : "Get alerts on this device even when PixelGarage is closed. Applies to this device only.";

  return (
    <div
      data-testid="push-toggle-card"
      className="card-cozy flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <BellRing className="h-5 w-5" />
        </span>
        <div>
          <h3 className="font-fredoka text-base font-bold text-foreground">Push notifications</h3>
          <p className="max-w-md font-nunito text-sm text-muted-foreground">{desc}</p>
        </div>
      </div>
      <div className="shrink-0 sm:pl-4">
        <Switch
          data-testid="setting-push-enabled"
          checked={on}
          disabled={!supported || busy || denied}
          onCheckedChange={toggle}
        />
      </div>
    </div>
  );
}
