import { useEffect, useState, useCallback } from 'react';
import { api, errorMessage } from '../services/api';
export function useResource<T = any>(path: string) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const reload = useCallback(async () => { setLoading(true); setError(''); try { setData(await api<T>(path)); } catch (e) { setError(errorMessage(e)); } finally { setLoading(false); } }, [path]);
  useEffect(() => { void reload(); }, [reload]);
  return { data, loading, error, reload, setData };
}
