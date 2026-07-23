import { useParams, useLocation, useNavigate, Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import RouteDetailContent from "@/components/RouteDetailContent";
import AdSlot from "@/components/AdSlot";

// Full standalone route page — used for direct/shared /routes/:id links and on
// larger viewports. In-app navigation on mobile uses the bottom drawer instead.
export default function RouteDetailPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const backTo =
    location.state?.from ||
    (user?.user_id ? "/garage?tab=routes" : "/feed?tab=routes");

  return (
    <div>
      <Link
        to={backTo}
        className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-sm font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Back to routes
      </Link>
      <RouteDetailContent
        key={id}
        id={id}
        variant="page"
        onDeleted={() => navigate(backTo)}
      />
      <AdSlot slot="" testid="ad-route-detail" className="mt-8" />
    </div>
  );
}
