/**
 * AuthContext — provides user authentication state across the app.
 */
import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authService } from '../services/authService';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const stored = authService.getToken();
    if (!stored) {
      setUser(null);
      setToken(null);
      setLoading(false);
      return;
    }

    // Check expiry via JWT payload
    try {
      const payload = JSON.parse(atob(stored.split('.')[1]));
      if (payload.exp && Date.now() / 1000 > payload.exp) {
        authService.logout();
        setUser(null);
        setToken(null);
        setLoading(false);
        return;
      }
    } catch {
      authService.logout();
      setUser(null);
      setToken(null);
      setLoading(false);
      return;
    }

    // Verify with backend /me
    try {
      const data = await authService.getCurrentUser();
      if (!data) {
        setUser(null);
        setToken(null);
      } else {
        setToken(stored);
        setUser(data);
      }
    } catch {
      authService.logout();
      setUser(null);
      setToken(null);
    } finally {
      setLoading(false);
    }
  }, []);

  // Run on mount
  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  function login(username, password, rememberMe) {
    return authService.login(username, password, rememberMe).then((data) => {
      setToken(data.access_token);
      setUser(data.user);
      return data;
    });
  }

  function logout() {
    authService.logout();
    setUser(null);
    setToken(null);
  }

  function updateProfile(education_level) {
    return authService.updateProfile(education_level).then((updatedUser) => {
      setUser(updatedUser);
      return updatedUser;
    });
  }

  const isAuthenticated = Boolean(user);

  return (
    <AuthContext.Provider value={{ 
      user, 
      token, 
      isAuthenticated, 
      login, 
      logout, 
      updateProfile,
      refreshUser, 
      loading 
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
