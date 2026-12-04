import { useCallback, useEffect, useRef, useState } from "react";

const DEFAULT_INTERVAL = Number(import.meta.env.VITE_POLL_INTERVAL) || 5000;

export function usePolling(fetcher, intervalMs = DEFAULT_INTERVAL, enabled = true) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const mountedRef = useRef(true);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  const execute = useCallback(async (isInitial = false) => {
    if (!mountedRef.current) return;
    if (isInitial) {
      setLoading(true);
    } else {
      setRefreshing(true);
    }
    try {
      const result = await fetcherRef.current();
      if (!mountedRef.current) return;
      setData(result);
      setError(null);
      setLastUpdated(new Date());
    } catch (err) {
      if (!mountedRef.current) return;
      setError(err?.response?.data?.message || err?.message || "Connection lost");
    } finally {
      if (mountedRef.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    if (!enabled) return;
    execute(true);
    const id = setInterval(() => execute(false), intervalMs);
    return () => {
      mountedRef.current = false;
      clearInterval(id);
    };
  }, [execute, intervalMs, enabled]);

  return {
    data,
    loading,
    refreshing,
    error,
    lastUpdated,
    refreshNow: () => execute(false),
  };
}
