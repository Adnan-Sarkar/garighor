import { useCallback, useEffect, useState } from 'react';

export function usePoll(load, intervalMs = 0) {
  const [state, setState] = useState({ data: null, error: '', loading: true });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let active = true;
    load().then(
      (data) => active && setState({ data, error: '', loading: false }),
      (error) => active && setState((prev) => ({ ...prev, error: error.message, loading: false })),
    );
    const timer = intervalMs ? setTimeout(() => setTick((value) => value + 1), intervalMs) : null;
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [load, intervalMs, tick]);

  const refresh = useCallback(() => setTick((value) => value + 1), []);
  return { ...state, refresh };
}
