import React, { createContext, useContext, useEffect, useState } from "react";
import { adminApi } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [admin, setAdmin] = useState(() => {
    try {
      const saved = localStorage.getItem("mrk_admin_user");
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("mrk_admin_token");
    if (!token) {
      setChecking(false);
      return;
    }
    adminApi
      .me()
      .then((user) => {
        setAdmin(user);
        localStorage.setItem("mrk_admin_user", JSON.stringify(user));
      })
      .catch(() => {
        localStorage.removeItem("mrk_admin_token");
        localStorage.removeItem("mrk_admin_user");
        setAdmin(null);
      })
      .finally(() => setChecking(false));
  }, []);

  const login = async (email, password) => {
    const data = await adminApi.login({ email, password });
    localStorage.setItem("mrk_admin_token", data.access_token);
    localStorage.setItem("mrk_admin_user", JSON.stringify(data.admin));
    setAdmin(data.admin);
    return data.admin;
  };

  const logout = () => {
    localStorage.removeItem("mrk_admin_token");
    localStorage.removeItem("mrk_admin_user");
    setAdmin(null);
  };

  return (
    <AuthContext.Provider value={{ admin, checking, login, logout, isAuthenticated: !!admin }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
