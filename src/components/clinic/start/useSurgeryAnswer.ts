import { useEffect, useState } from 'react';
import { searchSurgeries } from '@/lib/clinicApi';
import { SurgeryAnswer } from '@/types/surgery';

const TYPING_PAUSE_MS = 250;

/** What the app has for a surgery as it is named now, or null before the first answer. */
export function useSurgeryAnswer(name: string): SurgeryAnswer | null {
  const [answer, setAnswer] = useState<SurgeryAnswer | null>(null);

  useEffect(() => {
    const request = new AbortController();
    const timer = setTimeout(() => {
      // Without an answer the last one stands. The review page says what was compared.
      searchSurgeries(name, request.signal).then(setAnswer, () => {});
    }, TYPING_PAUSE_MS);
    return () => {
      clearTimeout(timer);
      request.abort();
    };
  }, [name]);

  return answer;
}
