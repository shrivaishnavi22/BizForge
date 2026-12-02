/**
 * AuthContext — Global authentication state and session management for BizForge AI.
 * Handles token persistence, login, registration, logout, and automatic session recovery.
 */
import { createContext, useContext, useState, useEffect } from 'react';
import {
  loginUser,
  registerUser,
  logoutUser,
  fetchCurrentUser,
} from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const cached = localStorage.getItem('bizforge_user');
      return cached ? JSON.parse(cached) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('bizforge_token'));
  const [loading, setLoading] = useState(true);

  // Validate token on mount
  useEffect(() => {
    let isMounted = true;
    async function initAuth() {
      const savedToken = localStorage.getItem('bizforge_token');
      if (!savedToken) {
        if (isMounted) {
          setUser(null);
          setLoading(false);
        }
        return;
      }

      const res = await fetchCurrentUser();
      if (!isMounted) return;

      if (res.data) {
        setUser(res.data);
        localStorage.setItem('bizforge_user', JSON.stringify(res.data));
      } else {
        // Token invalid or expired
        setUser(null);
        setToken(null);
        localStorage.removeItem('bizforge_token');
        localStorage.removeItem('bizforge_user');
      }
      setLoading(false);
    }

    initAuth();

    function handleAuthExpired() {
      setUser(null);
      setToken(null);
    }

    function handleLogout() {
      setUser(null);
      setToken(null);
    }

    window.addEventListener('bizforge_auth_expired', handleAuthExpired);
    window.addEventListener('bizforge_logout', handleLogout);

    return () => {
      isMounted = false;
      window.removeEventListener('bizforge_auth_expired', handleAuthExpired);
      window.removeEventListener('bizforge_logout', handleLogout);
    };
  }, []);

  async function login(email, password) {
    const res = await loginUser(email, password);
    if (res.data?.access_token) {
      setToken(res.data.access_token);
      setUser(res.data.user);
      return { success: true };
    }
    return { success: false, error: res.error || 'Authentication failed' };
  }

  async function register(data) {
    const res = await registerUser(data);
    if (res.data?.access_token) {
      setToken(res.data.access_token);
      setUser(res.data.user);
      return { success: true };
    }
    return { success: false, error: res.error || 'Registration failed' };
  }

  async function logout() {
    await logoutUser();
    setUser(null);
    setToken(null);
  }

  function updateUser(updatedUserData) {
    setUser(updatedUserData);
    localStorage.setItem('bizforge_user', JSON.stringify(updatedUserData));
  }

  const value = {
    user,
    token,
    loading,
    isAuthenticated: !!token && !!user,
    isAdmin: user?.role === 'admin',
    login,
    register,
    logout,
    updateUser,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}

