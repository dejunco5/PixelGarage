import { useEffect } from "react";
import { useParams, useLocation, useNavigate } from "react-router-dom";
import { useEventDrawer } from "@/context/EventDrawerContext";

// Direct/shared /events/:id links: show the event in the shared info shell over the events
// list. A ?photo=<id> deep link is carried over so that photo still opens.
export default function EventDetailPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { openEvent } = useEventDrawer();
  const backTo = location.state?.from || "/feed?view=events";

  useEffect(() => {
    const photo = new URLSearchParams(location.search).get("photo");
    navigate(photo ? `${backTo}${backTo.includes("?") ? "&" : "?"}photo=${encodeURIComponent(photo)}` : backTo, { replace: true });
    openEvent(id, { backLabel: "Back to Events", direct: true });
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}
