import { useEffect, useState } from 'react';

type Settled<Value> = { load: () => Promise<Value>; value?: Value; failure?: string };

/** Loads something for a page. `load` has to stay the same function until it loads something else. */
export function useLoaded<Value>(load: () => Promise<Value>) {
  const [settled, setSettled] = useState<Settled<Value> | null>(null);
  const current = settled?.load === load ? settled : null;
  const isSettled = current !== null;

  useEffect(() => {
    if (isSettled) return;
    let isWanted = true;
    const settle = (result: Omit<Settled<Value>, 'load'>) => {
      if (isWanted) setSettled({ load, ...result });
    };
    load().then(
      (value) => settle({ value }),
      (error: Error) => settle({ failure: error.message })
    );
    return () => {
      isWanted = false;
    };
  }, [load, isSettled]);

  return {
    value: current?.value ?? null,
    failure: current?.failure ?? null,
    retry: () => setSettled(null),
  };
}
