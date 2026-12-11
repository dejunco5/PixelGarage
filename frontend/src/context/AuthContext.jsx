import { createContext, useContext, useState, useEffect, useCallback, useRef } from "react";
import api from "@/lib/api";
import { disablePush } from "@/lib/push";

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
    } catch (err) {
      const status = err?.response?.status;
      if (status && status < 500) {
        setUser(ANON_USER);
        return;
      }
      // Server/network outage: keep whoever is signed in and quietly retry, instead of
      // showing a signed-out app until a manual reload.
      // (A first load stays in its loading state rather than pretending to be a guest.)
      setTimeout(() => checkAuthRef.current?.(), 5000);
    }
  }, []);
  const checkAuthRef = useRef(null);
  checkAuthRef.current = checkAuth;

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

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
    // The reset signs out every session, including this one.
    setUser(ANON_USER);
  };

  const verifyEmail = async (token) => {
    const { data } = await api.post("/auth/verify-email", { token });
    if (data?.login_required) return data;
    setUser(data);
    checkAuth();
    return data;
  };

  const logout = async () => {
    // Detach this device's push subscription so the next person here doesn't get this account's alerts.
    try {
      await Promise.race([disablePush(), new Promise((r) => setTimeout(r, 2000))]);
    } catch {
      /* ignore */
    }
    try {
      await api.post("/auth/logout");
    } catch {
      /* ignore */
    }
    setUser(ANON_USER);
  };

  return (
    <AuthContext.Provider
      value={{ user, setUser, checkAuth, login, mfaVerify, register, resendVerification, forgotPassword, resetPassword, verifyEmail, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}
