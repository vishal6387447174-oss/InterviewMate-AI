import { createContext, useContext, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { api, post, put } from '../services/api';
import type { User, Settings } from '../types';
const defaults: Settings = { theme: 'light', voice_enabled: true, volume: 0.8, save_transcript: false, timed_practice: false, microphone_id: '' };
interface Context { user: User | null; loading: boolean; settings: Settings; authenticate: (mode: string, data?: any) => Promise<void>; logout: () => Promise<void>; updateSettings: (data: Partial<Settings>) => Promise<void>; notify: (message: string) => void }
const AppContext = createContext<Context>(null!);
export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [settings, setSettings] = useState<Settings>(defaults);
  const [toast, setToast] = useState('');
  useEffect(() => { api('/auth/me').then(x => { setUser(x.user || x); return api('/settings'); }).then(x => setSettings({ ...defaults, ...x })).catch(() => {}).finally(() => setLoading(false)); }, []);
  useEffect(() => { document.documentElement.dataset.theme = settings.theme === 'system' ? (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light') : settings.theme; }, [settings.theme]);
  useEffect(() => { if (toast) { const timeout = setTimeout(() => setToast(''), 4200); return () => clearTimeout(timeout); } }, [toast]);
  async function authenticate(mode: string, data = {}) { const result = await post(`/auth/${mode}`, data); setUser(result.user || result); const prefs = await api('/settings'); setSettings({ ...defaults, ...prefs }); }
  async function logout() { await post('/auth/logout'); setUser(null); setSettings(defaults); }
  async function updateSettings(data: Partial<Settings>) { const result = await put('/settings', { ...settings, ...data }); setSettings({ ...settings, ...result }); }
  return <AppContext.Provider value={{ user, loading, settings, authenticate, logout, updateSettings, notify: setToast }}>{children}{toast && <div className="toast" role="status">{toast}</div>}</AppContext.Provider>;
}
export const useApp = () => useContext(AppContext);
