import { Navigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import RetroLoader from "@/components/RetroLoader";

export default function ProtectedRoute({ children }) {
  const { user } = useAuth();

  if (user === null) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <RetroLoader size="lg" />
      </div>
    );
  }
  if (user === false) return <Navigate to="/login" replace />;
  return children;
}
