import "@/App.css";
import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { themeMode } from "@/lib/themes";
import { Toaster } from "sonner";
import { AuthProvider } from "@/context/AuthContext";
import { ThemeProvider, useTheme } from "@/context/ThemeContext";
import ProtectedRoute from "@/components/ProtectedRoute";
import Layout from "@/components/Layout";
import AuthPage from "@/pages/AuthPage";
import VerifyEmailPage from "@/pages/VerifyEmailPage";
import ConfirmEmailChangePage from "@/pages/ConfirmEmailChangePage";
import ResetPasswordPage from "@/pages/ResetPasswordPage";
import HomePage from "@/pages/HomePage";
import ScanPage from "@/pages/ScanPage";
import GaragePage from "@/pages/GaragePage";
import ProfilePage from "@/pages/ProfilePage";
import PublicProfilePage from "@/pages/PublicProfilePage";
import FeedPage from "@/pages/FeedPage";
import MapPage from "@/pages/MapPage";
import RouteRecordPage from "@/pages/RouteRecordPage";
import EventCreatePage from "@/pages/EventCreatePage";
import RouteDetailPage from "@/pages/RouteDetailPage";
import EncyclopediaDetailPage from "@/pages/EncyclopediaDetailPage";
import EncyclopediaModelPage from "@/pages/EncyclopediaModelPage";
import EventDetailPage from "@/pages/EventDetailPage";
import LandmarkDetailPage from "@/pages/LandmarkDetailPage";
import SuggestLandmarkPage from "@/pages/SuggestLandmarkPage";
import KeyGuidePage from "@/pages/KeyGuidePage";
import SettingsPage from "@/pages/SettingsPage";
import PrivacyPage from "@/pages/PrivacyPage";
import TermsPage from "@/pages/TermsPage";
import SharePage from "@/pages/SharePage";
import GarageSharePage from "@/pages/GarageSharePage";
import SupportPage from "@/pages/SupportPage";
import WhatsNewPage from "@/pages/WhatsNewPage";
import WhatsNewPopup from "@/components/WhatsNewPopup";
import NotFoundPage from "@/pages/NotFoundPage";
import AdminPage from "@/pages/AdminPage";
import ConsentBanner from "@/components/ConsentBanner";
import NavigationManager from "@/components/NavigationManager";
import { SettingsProvider } from "@/context/SettingsContext";
import { ConfirmProvider } from "@/context/ConfirmContext";
import { RouteDrawerProvider } from "@/context/RouteDrawerContext";
import { EventDrawerProvider } from "@/context/EventDrawerContext";
import { LandmarkDrawerProvider } from "@/context/LandmarkDrawerContext";
import { VehicleDrawerProvider, VehicleDrawerHost } from "@/context/VehicleDrawerContext";
import { SignupPromptProvider } from "@/context/SignupPromptContext";
import { ReactionsProvider } from "@/context/ReactionsContext";

function AppRouter() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route path="/register" element={<Navigate to="/login?mode=register" replace />} />
      <Route path="/signup" element={<Navigate to="/login?mode=register" replace />} />
      <Route path="/verify-email" element={<VerifyEmailPage />} />
      <Route path="/confirm-email-change" element={<ConfirmEmailChangePage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/privacy" element={<PrivacyPage />} />
      <Route path="/terms" element={<TermsPage />} />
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
        <Route path="/capture" element={<ScanPage />} />
        <Route path="/scan" element={<Navigate to="/capture" replace />} />
        <Route path="/garage" element={<GaragePage />} />
        <Route path="/feed" element={<FeedPage />} />
        <Route path="/map" element={<MapPage />} />
        <Route path="/routes" element={<Navigate to="/garage?tab=routes" replace />} />
        <Route path="/routes/new" element={<RouteRecordPage />} />
        <Route path="/routes/:id" element={<RouteDetailPage />} />
        <Route path="/encyclopedia/model/:modelKey" element={<EncyclopediaModelPage />} />
        <Route path="/encyclopedia/:key" element={<EncyclopediaDetailPage />} />
        <Route path="/events/new" element={<EventCreatePage />} />
        <Route path="/events/:id" element={<EventDetailPage />} />
        <Route path="/landmarks/suggest" element={<SuggestLandmarkPage />} />
        <Route path="/landmarks/:id" element={<LandmarkDetailPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/guide/gemini-key" element={<KeyGuidePage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/u/:userId" element={<PublicProfilePage />} />
        <Route path="/support" element={<SupportPage />} />
        <Route path="/whats-new" element={<WhatsNewPage />} />
        <Route path="/admin" element={<AdminPage />} />
      </Route>
      <Route path="/" element={<Navigate to="/home" replace />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

// Inside ThemeProvider so the toast palette follows the app's light/dark mode.
function ThemedToaster() {
  const { appliedTheme } = useTheme();
  return (
    <Toaster
      theme={themeMode(appliedTheme)}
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
      <BrowserRouter>
        <ThemeProvider>
          <ThemedToaster />
          <AuthProvider>
            <SettingsProvider>
              <ConfirmProvider>
                <SignupPromptProvider>
                  <ReactionsProvider>
                    {/* Drawers render route/event content (ReactionBar), so they sit inside these. */}
                    <VehicleDrawerProvider>
                    <RouteDrawerProvider>
                      <EventDrawerProvider>
                      <LandmarkDrawerProvider>
                      <NavigationManager />
                      <VehicleDrawerHost />
                      <AppRouter />
                      <ConsentBanner />
                      <WhatsNewPopup />
                      </LandmarkDrawerProvider>
                      </EventDrawerProvider>
                    </RouteDrawerProvider>
                    </VehicleDrawerProvider>
                  </ReactionsProvider>
                </SignupPromptProvider>
              </ConfirmProvider>
            </SettingsProvider>
          </AuthProvider>
        </ThemeProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
