import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { setAccessToken } from "../../api/client";
import { authApi } from "./api";
import { AuthResponseData, ThemePreference, UserProfile } from "./types";

interface AuthContextValue {
  user: UserProfile | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  setSession: (data: AuthResponseData) => void;
  refreshProfile: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const REFRESH_STORAGE_KEY = "habitflow_refresh_token";
const ACCESS_STORAGE_KEY = "habitflow_access_token";

function applyTheme(theme: ThemePreference) {
  const root = document.documentElement;
  const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches;
  const useDark = theme === "dark" || (theme === "system" && prefersDark);
  root.classList.toggle("dark", useDark);
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const setSession = useCallback((data: AuthResponseData) => {
    setAccessToken(data.access);
    sessionStorage.setItem(ACCESS_STORAGE_KEY, data.access);
    sessionStorage.setItem(REFRESH_STORAGE_KEY, data.refresh);
    setUser(data.user);
    applyTheme(data.user.theme);
  }, []);

  const refreshProfile = useCallback(async () => {
    const res = await authApi.getProfile();
    setUser(res.data);
    applyTheme(res.data.theme);
  }, []);

  const logout = useCallback(async () => {
    const refresh = sessionStorage.getItem(REFRESH_STORAGE_KEY);
    try {
      await authApi.logout(refresh);
    } catch {
      // Ignore logout transport failures while clearing client session
    } finally {
      setAccessToken(null);
      sessionStorage.removeItem(ACCESS_STORAGE_KEY);
      sessionStorage.removeItem(REFRESH_STORAGE_KEY);
      setUser(null);
      queryClient.clear();
    }
  }, [queryClient]);

  useEffect(() => {
    const onAuthExpired = () => {
      setAccessToken(null);
      setUser(null);
      queryClient.clear();
    };
    window.addEventListener("habitflow:auth-expired", onAuthExpired);

    const storedAccess = sessionStorage.getItem(ACCESS_STORAGE_KEY);
    if (!storedAccess) {
      setIsLoading(false);
      return () => window.removeEventListener("habitflow:auth-expired", onAuthExpired);
    }
    setAccessToken(storedAccess);
    authApi
      .getProfile()
      .then((res) => {
        setUser(res.data);
        applyTheme(res.data.theme);
      })
      .catch(() => {
        setAccessToken(null);
        sessionStorage.removeItem(ACCESS_STORAGE_KEY);
        sessionStorage.removeItem(REFRESH_STORAGE_KEY);
      })
      .finally(() => setIsLoading(false));

    return () => window.removeEventListener("habitflow:auth-expired", onAuthExpired);
  }, [queryClient]);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: Boolean(user),
        setSession,
        refreshProfile,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
