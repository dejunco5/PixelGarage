import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarPlus } from "lucide-react";
import PageHeader from "@/components/PageHeader";
import FirstUseTip from "@/components/FirstUseTip";
import { TIPS } from "@/lib/tips";
import EventFormFields from "@/components/EventFormFields";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";

// Full-page "Host an event" form, mirroring the capture page. Opened from the
// create menu (center "+"). Editing an existing event still uses the EventForm modal.
export default function EventCreatePage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const isGuest = user?.is_guest;

  useEffect(() => {
    if (isGuest) {
      promptSignup("Sign up for a free account to host an event.");
      navigate("/feed?view=events", { replace: true });
    }
  }, [isGuest, navigate, promptSignup]);

  if (isGuest) return null;

  return (
    <div data-testid="event-create-page">
      <PageHeader
        icon={CalendarPlus}
        title="Host an event"
        subtitle="Gather drivers for a real-world meetup — set the place, time, and details."
        testid="event-create-header"
      />

      <div className="mx-auto max-w-lg">
        <FirstUseTip id="meetup" {...TIPS.meetup} className="mb-5" />
        <EventFormFields onSaved={(d) => navigate(`/events/${d.id}`, { replace: true })} />
      </div>
    </div>
  );
}
