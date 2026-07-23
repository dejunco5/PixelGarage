import { useParams, useLocation, useNavigate, Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import EventDetail from "@/components/EventDetail";
import AdSlot from "@/components/AdSlot";

// Full standalone event page — used for direct/shared /events/:id links and on
// larger viewports. In-app navigation on mobile uses the bottom drawer instead.
export default function EventDetailPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const backTo = location.state?.from || "/feed?view=events";

  return (
    <div>
      <Link
        to={backTo}
        className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-sm font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Back to Events
      </Link>
      <EventDetail key={id} eventId={id} onChanged={() => {}} />
      <AdSlot slot="" testid="ad-event-detail" className="mt-8" />
    </div>
  );
}
