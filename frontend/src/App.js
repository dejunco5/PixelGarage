import "@/App.css";
import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider } from "@/context/AuthContext";
import { ThemeProvider } from "@/context/ThemeContext";
import ProtectedRoute from "@/components/ProtectedRoute";
import AuthCallback from "@/components/AuthCallback";
import Layout from "@/components/Layout";
import AuthPage from "@/pages/AuthPage";
import VerifyEmailPage from "@/pages/VerifyEmailPage";
import ResetPasswordPage from "@/pages/ResetPasswordPage";
import HomePage from "@/pages/HomePage";
import ScanPage from "@/pages/ScanPage";
import GaragePage from "@/pages/GaragePage";
import ProfilePage from "@/pages/ProfilePage";
import PublicProfilePage from "@/pages/PublicProfilePage";
import FeedPage from "@/pages/FeedPage";
import MapPage from "@/pages/MapPage";
import RouteRecordPage from "@/pages/RouteRecordPage";
import RouteDetailPage from "@/pages/RouteDetailPage";
import EventDetailPage from "@/pages/EventDetailPage";
import SubscribePage from "@/pages/SubscribePage";
import WelcomePage from "@/pages/WelcomePage";
import SettingsPage from "@/pages/SettingsPage";
import PrivacyPage from "@/pages/PrivacyPage";
import TermsPage from "@/pages/TermsPage";
import RefundPage from "@/pages/RefundPage";
import SharePage from "@/pages/SharePage";
import GarageSharePage from "@/pages/GarageSharePage";
import SupportPage from "@/pages/SupportPage";
import NotFoundPage from "@/pages/NotFoundPage";
import AdminPage from "@/pages/AdminPage";
import ConsentBanner from "@/components/ConsentBanner";
import NavigationManager from "@/components/NavigationManager";
import { SettingsProvider } from "@/context/SettingsContext";
import { ConfirmProvider } from "@/context/ConfirmContext";
import { RouteDrawerProvider } from "@/context/RouteDrawerContext";
import { EventDrawerProvider } from "@/context/EventDrawerContext";
import { SignupPromptProvider } from "@/context/SignupPromptContext";
import { ReactionsProvider } from "@/context/ReactionsContext";

function AppRouter() {
  const location = useLocation();
  // Process Google OAuth session_id (URL fragment) before any route/auth check.
  if (location.hash?.includes("session_id=")) {
    return <AuthCallback />;
  }
  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route path="/verify-email" element={<VerifyEmailPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/privacy" element={<PrivacyPage />} />
      <Route path="/terms" element={<TermsPage />} />
      <Route path="/refund" element={<RefundPage />} />
      <Route path="/s/:shareId" element={<SharePage />} />
      <Route path="/gs/:shareId" element={<GarageSharePage />} />
      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route path="/home" element={<HomePage />} />
        <Route path="/scan" element={<ScanPage />} />
        <Route path="/garage" element={<GaragePage />} />
        <Route path="/feed" element={<FeedPage />} />
        <Route path="/map" element={<MapPage />} />
        <Route path="/routes" element={<Navigate to="/garage?tab=routes" replace />} />
        <Route path="/routes/new" element={<RouteRecordPage />} />
        <Route path="/routes/:id" element={<RouteDetailPage />} />
        <Route path="/events/:id" element={<EventDetailPage />} />
        <Route path="/pro" element={<Navigate to="/subscribe" replace />} />
        <Route path="/subscribe" element={<SubscribePage />} />
        <Route path="/welcome" element={<WelcomePage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/u/:userId" element={<PublicProfilePage />} />
        <Route path="/support" element={<SupportPage />} />
        <Route path="/admin" element={<AdminPage />} />
      </Route>
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

function App() {
  // Gentle parallax drift on the fixed vehicle-sprite background.
  useEffect(() => {
    let raf = 0;
    const onScroll = () => {
      if (raf) return;
      raf = requestAnimationFrame(() => {
        const reduce = document.documentElement.classList.contains("reduce-motion");
        const shift = reduce ? 0 : -(window.scrollY * 0.15);
        document.documentElement.style.setProperty("--bg-shift", `${shift}px`);
        raf = 0;
      });
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      if (raf) cancelAnimationFrame(raf);
    };
  }, []);

  return (
    <div className="App">
      <Toaster
        position="top-right"
        offset={{ top: "calc(var(--app-header-h, 64px) + 12px)", right: "16px" }}
        mobileOffset={{ top: "calc(var(--app-header-h, 64px) + 8px)", right: "12px", left: "12px" }}
        toastOptions={{
          style: {
            background: "hsl(var(--card))",
            border: "2px solid hsl(var(--border))",
            borderBottomWidth: "4px",
            borderRadius: "0.75rem",
            boxShadow: "0 4px 0 0 hsl(var(--border) / 0.4)",
            fontFamily: "Nunito, sans-serif",
            color: "hsl(var(--card-foreground))",
          },
        }}
      />
      <BrowserRouter>
        <ThemeProvider>
          <AuthProvider>
            <SettingsProvider>
              <ConfirmProvider>
                <RouteDrawerProvider>
                  <EventDrawerProvider>
                    <SignupPromptProvider>
                      <ReactionsProvider>
                      <NavigationManager />
                      <AppRouter />
                      <ConsentBanner />
                      </ReactionsProvider>
                    </SignupPromptProvider>
                  </EventDrawerProvider>
                </RouteDrawerProvider>
              </ConfirmProvider>
            </SettingsProvider>
          </AuthProvider>
        </ThemeProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
