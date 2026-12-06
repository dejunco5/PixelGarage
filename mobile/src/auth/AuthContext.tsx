import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from "react";
import { api, setToken, loadToken } from "@/src/api/client";
import { registerForPush } from "@/src/push/register";

export type User = Record<string, any> & {
  user_id?: string;
  is_guest?: boolean;
  is_anonymous?: boolean;
  is_admin?: boolean;
  name?: string;
};

const ANON_USER: User = { is_guest: true, is_anonymous: true, name: "Guest", preferences: {} };

type AuthValue = {
  user: User | null; // null = checking, ANON = guest, object = authed
  ready: boolean;
  isAuthed: boolean;
  setUser: (u: User | null) => void;
  checkAuth: () => Promise<void>;
  login: (email: string, password: string) => Promise<any>;
  mfaVerify: (code: string) => Promise<any>;
  register: (name: string, email: string, password: string, acceptedTerms?: boolean) => Promise<any>;
  resendVerification: (email: string) => Promise<void>;
  forgotPassword: (email: string) => Promise<void>;
  resetPassword: (token: string, newPassword: string) => Promise<void>;
  verifyEmail: (token: string) => Promise<any>;
  demoLogin: () => Promise<any>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthValue | null>(null);
export const useAuth = () => useContext(AuthContext) as AuthValue;

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const mfaPending = useRef<string | null>(null);

  const checkAuth = useCallback(async () => {
    try {
      const token = await loadToken();
      if (!token) {
        setUser(ANON_USER);
        return;
      }
      const data = await api.get("/auth/session");
      if (data?.authenticated && data.user) {
        setUser(data.user);
        registerForPush();
      } else {
        await setToken(null);
        setUser(ANON_USER);
      }
    } catch {
      setUser(ANON_USER);
    }
  }, []);

  useEffect(() => {
    (async () => {
      await checkAuth();
      setReady(true);
    })();
  }, [checkAuth]);

  const login = async (email: string, password: string) => {
    const data = await api.post("/auth/login", { email, password });
    if (data?.mfa_required) {
      mfaPending.current = data.mfa_pending || null;
      return data;
    }
    if (data?.session_token) await setToken(data.session_token);
    setUser(data);
    checkAuth();
    return data;
  };

  const mfaVerify = async (code: string) => {
    const extra = mfaPending.current ? { "X-MFA-Pending": mfaPending.current } : undefined;
    const data = await api.post("/auth/mfa/verify", { code }, { extra });
    if (data?.session_token) await setToken(data.session_token);
    mfaPending.current = null;
    setUser(data);
    checkAuth();
    return data;
  };

  const register = async (name: string, email: string, password: string, acceptedTerms = false) => {
    return await api.post("/auth/register", { name, email, password, accepted_terms: acceptedTerms });
  };

  const resendVerification = async (email: string) => {
    await api.post("/auth/resend-verification", { email });
  };
  const forgotPassword = async (email: string) => {
    await api.post("/auth/forgot-password", { email });
  };
  const resetPassword = async (token: string, newPassword: string) => {
    await api.post("/auth/reset-password", { token, new_password: newPassword });
  };
  const verifyEmail = async (token: string) => {
    const data = await api.post("/auth/verify-email", { token });
    if (data?.session_token) await setToken(data.session_token);
    setUser(data);
    checkAuth();
    return data;
  };
  const demoLogin = async () => {
    const data = await api.post("/auth/demo");
    if (data?.session_token) await setToken(data.session_token);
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
    await setToken(null);
    setUser(ANON_USER);
  };

  const isAuthed = !!(user && !user.is_guest && !user.is_anonymous);

  return (
    <AuthContext.Provider
      value={{
        user,
        ready,
        isAuthed,
        setUser,
        checkAuth,
        login,
        mfaVerify,
        register,
        resendVerification,
        forgotPassword,
        resetPassword,
        verifyEmail,
        demoLogin,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
