import { useState, useEffect } from "react";
import EventFormFields from "@/components/EventFormFields";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from "@/components/ui/drawer";

const MOBILE_QUERY = "(max-width: 767px)";

// Modal wrapper used for EDITING an existing event (from its detail view).
// New-event hosting now lives on the full-page EventCreatePage.
export default function EventForm({ open, onOpenChange, event, onSaved }) {
  const [mobile, setMobile] = useState(
    typeof window !== "undefined" && window.matchMedia(MOBILE_QUERY).matches
  );

  useEffect(() => {
    const mq = window.matchMedia(MOBILE_QUERY);
    const onChange = () => setMobile(mq.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const editing = !!event;
  const heading = editing ? "Edit event" : "Host an event";
  const fields = open ? (
    <EventFormFields
      key={event?.id || "new"}
      event={event}
      onSaved={(d) => { onSaved?.(d); onOpenChange(false); }}
    />
  ) : null;

  if (mobile) {
    return (
      <Drawer open={open} onOpenChange={onOpenChange}>
        <DrawerContent data-testid="event-form" className="z-[130] max-h-[94vh] border-2 border-border">
          <DrawerHeader className="pb-2">
            <DrawerTitle className="font-fredoka text-left">{heading}</DrawerTitle>
          </DrawerHeader>
          <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-8">{fields}</div>
        </DrawerContent>
      </Drawer>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="flex max-h-[90vh] flex-col gap-0 overflow-hidden p-0 sm:max-w-lg" data-testid="event-form">
        <DialogHeader className="px-6 pb-4 pt-6">
          <DialogTitle className="font-fredoka">{heading}</DialogTitle>
          <DialogDescription className="sr-only">Fill in the event details, set a location on the map, and choose a date and time.</DialogDescription>
        </DialogHeader>
        <div className="overflow-y-auto px-6 pb-6">{fields}</div>
      </DialogContent>
    </Dialog>
  );
}
