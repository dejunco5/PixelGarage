import { useAuth } from "@/context/AuthContext";
import RetroLoader from "@/components/RetroLoader";

export default function ProtectedRoute({ children }) {
  const { user } = useAuth();

  // null = still checking the session. Anonymous visitors (ANON_USER) and
  // signed-in users both render the app — there is no login wall.
  if (user === null) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <RetroLoader size="lg" />
      </div>
    );
  }
  return children;
}
