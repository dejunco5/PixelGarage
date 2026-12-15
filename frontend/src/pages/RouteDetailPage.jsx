import { useEffect } from "react";
import { useParams, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";

// Direct/shared /routes/:id links: show the route in the shared info shell over a sensible
// background page (the routes list), so closing it lands somewhere useful.
export default function RouteDetailPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { openRoute } = useRouteDrawer();
  const backTo = location.state?.from || (user?.user_id ? "/garage?tab=routes" : "/feed?tab=routes");

  useEffect(() => {
    navigate(backTo, { replace: true });
    openRoute(id, { backLabel: backTo.includes("tab=routes") ? "Back to routes" : "Back", direct: true });
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}
