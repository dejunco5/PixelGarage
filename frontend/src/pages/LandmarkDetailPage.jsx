import { useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";

// Direct/shared /landmarks/:id links: the landmark info page over the Community Landmarks tab.
export default function LandmarkDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { openLandmark } = useLandmarkDrawer();
  useEffect(() => {
    navigate("/feed?tab=landmarks", { replace: true });
    openLandmark(id, { backLabel: "Back to Landmarks" });
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}
