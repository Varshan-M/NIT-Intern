"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { AuthUser, UserRole } from "./api";

interface AuthContextValue {
  user: AuthUser | null;
  ready: boolean;
  login: (name: string, email: string, role: UserRole) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem("arusuvai_user");
      if (raw) {
        setUser(JSON.parse(raw) as AuthUser);
      }
    } catch {
      // ignore storage errors
    } finally {
      setReady(true);
    }
  }, []);

  const login = (name: string, email: string, role: UserRole) => {
    const cleanEmail = email.trim().toLowerCase();
    const uid = cleanEmail.replace(/[^a-z0-9]/g, "-") || "user";
    const nextUser: AuthUser = {
      uid,
      email: cleanEmail,
      name: name.trim(),
      role,
    };
    localStorage.setItem("arusuvai_user", JSON.stringify(nextUser));
    setUser(nextUser);
  };

  const logout = () => {
    localStorage.removeItem("arusuvai_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, ready, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
