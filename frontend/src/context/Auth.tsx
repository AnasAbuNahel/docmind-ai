import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, type ReactNode } from "react";
import { api, ApiError } from "../lib/api";
import type { User } from "../lib/types";

interface AuthValue {
  user: User | null;
  loading: boolean;
  signIn: (mode: "login" | "register", body: { email: string; password: string; name?: string }) => Promise<void>;
  signOut: () => Promise<void>;
}

const Ctx = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const me = useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      try {
        return (await api<{ user: User }>("/auth/me")).user;
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null;
        throw e;
      }
    },
    retry: false,
    staleTime: Infinity,
  });

  // Drop every cached query that belongs to the previous account (but keep the "me" observer).
  const resetUserData = () => qc.removeQueries({ predicate: (q) => q.queryKey[0] !== "me" });

  const value: AuthValue = {
    user: me.data ?? null,
    loading: me.isLoading,
    signIn: async (mode, body) => {
      const { user } = await api<{ user: User }>(`/auth/${mode}`, { method: "POST", body });
      resetUserData();
      qc.setQueryData(["me"], user);
    },
    signOut: async () => {
      await api("/auth/logout", { method: "POST" });
      resetUserData();
      qc.setQueryData(["me"], null);
    },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
}
