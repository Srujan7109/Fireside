import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'; import * as auth from '../api/auth'; import type { User } from '../api/types';
interface Session { user: User | null; loading: boolean; refresh: () => Promise<void>; logout: () => Promise<void>; setUser: (user: User | null) => void }
const Context = createContext<Session | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) { const [user, setUser] = useState<User | null>(null); const [loading, setLoading] = useState(true);
  const refresh = async () => { if (!localStorage.getItem('token')) { setUser(null); setLoading(false); return; } try { setUser(await auth.me()); } catch { setUser(null); } finally { setLoading(false); } };
  const logout = async () => { try { await auth.logout(); } finally { localStorage.removeItem('token'); setUser(null); } };
  useEffect(() => { void refresh(); const expired = () => setUser(null); window.addEventListener('session-expired', expired); return () => window.removeEventListener('session-expired', expired); }, []);
  return <Context.Provider value={{ user, loading, refresh, logout, setUser }}>{children}</Context.Provider>;
}
export function useAuth() { const value = useContext(Context); if (!value) throw new Error('AuthProvider is missing'); return value; }
