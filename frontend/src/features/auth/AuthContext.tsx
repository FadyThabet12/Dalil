import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, tokenStore } from "../../services/api";
import type { User } from "../../types/api";

interface AuthCtx { user: User | null; loading: boolean; login: (e: string, p: string) => Promise<void>; register: (e: string, n: string, p: string) => Promise<void>; logout: () => void }
const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(!!tokenStore.get());

  useEffect(() => {
    if (tokenStore.get()) api.me().then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false));
    const onUnauth = () => setUser(null);
    window.addEventListener("adip:unauthorized", onUnauth);
    return () => window.removeEventListener("adip:unauthorized", onUnauth);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await api.login(email, password);
    tokenStore.set(access_token);
    setUser(await api.me());
  }, []);
  const register = useCallback(async (email: string, name: string, password: string) => {
    await api.register(email, name, password);
    await login(email, password);
  }, [login]);
  const logout = useCallback(() => { tokenStore.clear(); setUser(null); }, []);

  const value = useMemo(() => ({ user, loading, login, register, logout }), [user, loading, login, register, logout]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth outside AuthProvider");
  return c;
}
