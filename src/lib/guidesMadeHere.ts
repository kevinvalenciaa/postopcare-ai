import { NewGuide } from '@/types/clinicGuide';
import { createBrowserStore, useStored } from './browserStore';
import { readToday } from './surgeryDate';

const MOST_KEPT = 10;

/** A guide that was started in this browser. The API has no such list, because it has no sign-in. */
export interface GuideMadeHere {
  id: string;
  name: string;
  /** YYYY-MM-DD */
  madeOn: string;
}

const store = createBrowserStore<GuideMadeHere[]>({
  key: 'guides-made-here',
  storage: () => localStorage,
  restore: (stored) => (Array.isArray(stored) ? stored.filter(isGuide) : []),
});

/** The newest first. */
export function useGuidesMadeHere(): GuideMadeHere[] {
  return useStored(store);
}

export function keepGuide({ id, operationName }: NewGuide) {
  const guide: GuideMadeHere = { id, name: operationName, madeOn: readToday() };
  store.write([guide, ...store.read()].slice(0, MOST_KEPT));
}

export function removeFromList(id: string) {
  store.write(store.read().filter((guide) => guide.id !== id));
}

function isGuide(stored: unknown): stored is GuideMadeHere {
  const { id, name, madeOn } = (stored ?? {}) as Partial<GuideMadeHere>;
  return (
    typeof id === 'string' &&
    typeof name === 'string' &&
    !Number.isNaN(Date.parse(madeOn ?? ''))
  );
}
