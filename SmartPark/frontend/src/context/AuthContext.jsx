import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authService } from "../services/authService";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchMe = useCallback(async () => {
    const token = localStorage.getItem("smartpark_access_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const res = await authService.me();
      const loadedUser = res?.data?.user || null;
      setUser(loadedUser);
      return loadedUser;
    } catch {
      localStorage.removeItem("smartpark_access_token");
      localStorage.removeItem("smartpark_refresh_token");
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMe();
  }, [fetchMe]);

  const setSession = useCallback((userData, accessToken, refreshToken) => {
    if (accessToken) localStorage.setItem("smartpark_access_token", accessToken);
    if (refreshToken) localStorage.setItem("smartpark_refresh_token", refreshToken);
    setUser(userData);
  }, []);

  const login = useCallback(
    async (email, password) => {
      const res = await authService.login({ email, password });
      const { user: u, access_token, refresh_token } = res.data;
      setSession(u, access_token, refresh_token);
      return u;
    },
    [setSession]
  );

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch {
      // Ignore network errors during logout cleanup
    } finally {
      localStorage.removeItem("smartpark_access_token");
      localStorage.removeItem("smartpark_refresh_token");
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        logout,
        setSession,
        refreshUser: fetchMe,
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
