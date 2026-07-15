import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider } from "@/context/AuthContext";
import ProtectedRoute from "@/components/ProtectedRoute";
import AuthCallback from "@/components/AuthCallback";
import Layout from "@/components/Layout";
import AuthPage from "@/pages/AuthPage";
import ScanPage from "@/pages/ScanPage";
import GaragePage from "@/pages/GaragePage";
import ProfilePage from "@/pages/ProfilePage";
import FeedPage from "@/pages/FeedPage";
import MapPage from "@/pages/MapPage";

function AppRouter() {
  const location = useLocation();
  // Process Google OAuth session_id (URL fragment) before any route/auth check.
  if (location.hash?.includes("session_id=")) {
    return <AuthCallback />;
  }
  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route path="/scan" element={<ScanPage />} />
        <Route path="/garage" element={<GaragePage />} />
        <Route path="/feed" element={<FeedPage />} />
        <Route path="/map" element={<MapPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>
      <Route path="*" element={<Navigate to="/scan" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <div className="App">
      <Toaster
        theme="dark"
        position="top-right"
        toastOptions={{
          style: {
            background: "#0b0c10",
            border: "1px solid rgba(0,255,255,0.3)",
            borderRadius: 0,
            fontFamily: "JetBrains Mono, monospace",
            color: "#fff",
          },
        }}
      />
      <BrowserRouter>
        <AuthProvider>
          <AppRouter />
        </AuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
