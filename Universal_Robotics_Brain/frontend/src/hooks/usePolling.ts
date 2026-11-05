import { useState, useEffect, useCallback, useRef } from 'react';

export function usePolling<T>(
  fetcher: () => Promise<T>,
  intervalMs: number = 5000,
  enabled: boolean = true,
  /**
   * Optional stable identity tokens. When any of these change value, the hook
   * triggers an immediate refetch (instead of waiting for the next interval
   * tick). Use this when the fetcher's closure changes with parent state —
   * e.g. category / difficulty / search filters. Pass already-stable values
   * (useMemo() strings/primitives), never raw object literals.
   */
  deps: ReadonlyArray<unknown> = []
) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;
  const isFirstMount = useRef(true);

  const refresh = useCallback(async () => {
    try {
      setLoading(true);
      const result = await fetcherRef.current();
      setData(result);
      setError(null);
      setLastUpdate(new Date());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }, []);

  // Initial mount + interval polling
  useEffect(() => {
    if (!enabled) return;
    refresh();
    const id = setInterval(refresh, intervalMs);
    return () => clearInterval(id);
  }, [intervalMs, enabled, refresh]);

  // Refetch immediately when caller-supplied deps change (skip first mount —
  // the mount effect above already handled that initial fetch).
  useEffect(() => {
    if (!enabled) return;
    if (isFirstMount.current) {
      isFirstMount.current = false;
      return;
    }
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, loading, error, lastUpdate, refresh };
}
