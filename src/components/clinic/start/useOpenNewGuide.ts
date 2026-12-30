import { useCallback, useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { keepGuide } from '@/lib/guidesMadeHere';
import { NewGuide } from '@/types/clinicGuide';

/** Keeps a new guide in this browser's list, and opens it unless the person has left the page. */
export function useOpenNewGuide(): (guide: NewGuide) => void {
  const router = useRouter();
  const isStillHere = useRef(false);
  useEffect(() => {
    isStillHere.current = true;
    return () => {
      isStillHere.current = false;
    };
  }, []);

  return useCallback(
    (guide) => {
      keepGuide(guide);
      if (isStillHere.current) router.push(`/guides/${guide.id}/review`);
    },
    [router]
  );
}
