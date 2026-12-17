import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api, login as apiLogin, logout as apiLogout, tokenStore } from "./api";
import type { Me } from "./types";

interface AuthContextValue {
  me: Me | null;
  loading: boolean;
  signIn: (login: string, password: string) => Promise<void>;
  signOut: () => void;
  refresh: () => Promise<void>;
  hasRole: (...codes: string[]) => boolean;
  can: (permission: Permission) => boolean;
}

export type Permission =
  | "manage_users"
  | "edit_normative"
  | "edit_equipment"
  | "manage_works"
  | "view_reports";

const ROLE_PERMISSIONS: Record<Permission, string[]> = {
  manage_users: ["ADMIN"],
  edit_normative: ["ADMIN", "NORMATIVE_SPECIALIST"],
  edit_equipment: ["ADMIN", "NORMATIVE_SPECIALIST", "EQUIPMENT_SPECIALIST"],
  manage_works: ["ADMIN", "NORMATIVE_SPECIALIST", "TOR_SPECIALIST"],
  view_reports: ["ADMIN", "NORMATIVE_SPECIALIST", "TOR_SPECIALIST", "MANAGER", "EQUIPMENT_SPECIALIST"],
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!tokenStore.access) {
      setMe(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<Me>("/auth/me/");
      setMe(data);
    } catch {
      setMe(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const signIn = useCallback(
    async (login: string, password: string) => {
      await apiLogin(login, password);
      const { data } = await api.get<Me>("/auth/me/");
      setMe(data);
    },
    [],
  );

  const signOut = useCallback(() => {
    apiLogout();
    setMe(null);
  }, []);

  const hasRole = useCallback(
    (...codes: string[]) => {
      if (!me) return false;
      if (me.is_superuser) return true;
      return codes.some((code) => me.roles.includes(code));
    },
    [me],
  );

  const can = useCallback(
    (permission: Permission) => {
      if (!me) return false;
      if (me.is_superuser) return true;
      return ROLE_PERMISSIONS[permission].some((code) => me.roles.includes(code));
    },
    [me],
  );

  const value = useMemo(
    () => ({ me, loading, signIn, signOut, refresh, hasRole, can }),
    [me, loading, signIn, signOut, refresh, hasRole, can],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth должен использоваться внутри AuthProvider");
  return context;
}
