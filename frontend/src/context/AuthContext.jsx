import { createContext, useContext, useState, useEffect, useCallback } from "react";
import api from "@/lib/api";
import { setPaddleCustomer } from "@/lib/paddle";

const AuthContext = createContext(null);

export const useAuth = () => useContext(AuthContext);

// Logged-out visitors browse as an anonymous guest — no DB row, no cookie.
// is_guest drives the existing read-only/sign-up-nudge UX across the app.
const ANON_USER = { is_guest: true, is_anonymous: true, name: "Guest", preferences: {} };

export function AuthProvider({ children }) {
  // null = checking, ANON_USER = anonymous visitor, object = authenticated
  const [user, setUser] = useState(null);

  const syncTimezone = (u) => {
    if (!u || u.is_guest || u.timezone_manual) return;
    let tz;
    try {
      tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    } catch {
      return;
    }
    if (!tz || tz === u.timezone) return;
    api
      .post("/profile/timezone", { timezone: tz })
      .then(() => setUser((prev) => (prev ? { ...prev, timezone: tz } : prev)))
      .catch(() => {});
  };

  const checkAuth = useCallback(async () => {
    try {
      const { data } = await api.get("/auth/session");
      if (data.authenticated && data.user) {
        setUser(data.user);
        syncTimezone(data.user);
      } else {
        setUser(ANON_USER);
      }
    } catch {
      setUser(ANON_USER);
    }
  }, []);

  useEffect(() => {
    // If returning from Google OAuth, let AuthCallback exchange the session first.
    if (window.location.hash?.includes("session_id=")) return;
    checkAuth();
  }, [checkAuth]);

  // Keep Paddle Retain aware of the signed-in customer (before any checkout).
  useEffect(() => {
    setPaddleCustomer(user?.paddle_customer_id);
  }, [user?.paddle_customer_id]);

  const login = async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    if (data && data.mfa_required) return data; // caller shows the TOTP step
    setUser(data);
    checkAuth(); // enrich with pro status + scan usage
    return data;
  };

  const mfaVerify = async (code) => {
    const { data } = await api.post("/auth/mfa/verify", { code });
    setUser(data);
    checkAuth();
    return data;
  };

  const register = async (name, email, password, acceptedTerms = false) => {
    // Hard email-gate: registration no longer creates a session. The backend
    // sends a verification link; the user is logged in only after verifying.
    const { data } = await api.post("/auth/register", { name, email, password, accepted_terms: acceptedTerms });
    return data; // { status: "verification_sent", email }
  };

  const resendVerification = async (email) => {
    await api.post("/auth/resend-verification", { email });
  };

  const forgotPassword = async (email) => {
    await api.post("/auth/forgot-password", { email });
  };

  const resetPassword = async (token, newPassword) => {
    await api.post("/auth/reset-password", { token, new_password: newPassword });
  };

  const verifyEmail = async (token) => {
    const { data } = await api.post("/auth/verify-email", { token });
    setUser(data);
    checkAuth();
    return data;
  };

  const startDemo = async () => {
    const { data } = await api.post("/auth/demo");
    setUser(data);
    checkAuth();
    return data;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      /* ignore */
    }
    setUser(ANON_USER);
  };

  const loginWithGoogle = () => {
    // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    const redirectUrl = window.location.origin + "/scan";
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <AuthContext.Provider
      value={{ user, setUser, checkAuth, login, mfaVerify, register, resendVerification, forgotPassword, resetPassword, verifyEmail, startDemo, logout, loginWithGoogle }}
    >
      {children}
    </AuthContext.Provider>
  );
}
