import { useEffect, useState } from "react";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription,
} from "@/components/ui/drawer";

// Bottom drawer on small screens OR short landscape phones; centered dialog otherwise.
function useDrawerLayout() {
  const query = "(max-width: 767px), (max-height: 600px) and (orientation: landscape)";
  const [drawer, setDrawer] = useState(
    typeof window !== "undefined" ? window.matchMedia(query).matches : false
  );
  useEffect(() => {
    const mq = window.matchMedia(query);
    const on = () => setDrawer(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  return drawer;
}

export function ResponsiveModal({ open, onOpenChange, title, description, testid, children }) {
  const drawer = useDrawerLayout();

  if (drawer) {
    return (
      <Drawer open={open} onOpenChange={onOpenChange}>
        <DrawerContent data-testid={testid} className="max-h-[94vh]">
          <DrawerHeader className="text-left">
            <DrawerTitle className="font-fredoka text-section text-foreground">{title}</DrawerTitle>
            {description && (
              <DrawerDescription className="font-nunito text-muted-foreground">
                {description}
              </DrawerDescription>
            )}
          </DrawerHeader>
          <div className="overflow-y-auto px-4 pb-8">{children}</div>
        </DrawerContent>
      </Drawer>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        data-testid={testid}
        className="flex max-h-[88vh] max-w-lg flex-col gap-0 overflow-hidden p-0"
      >
        <DialogHeader className="px-6 pb-4 pt-6">
          <DialogTitle className="font-fredoka text-section text-foreground">{title}</DialogTitle>
          {description && (
            <DialogDescription className="font-nunito text-muted-foreground">
              {description}
            </DialogDescription>
          )}
        </DialogHeader>
        <div className="overflow-y-auto px-6 pb-6">{children}</div>
      </DialogContent>
    </Dialog>
  );
}

export default ResponsiveModal;
