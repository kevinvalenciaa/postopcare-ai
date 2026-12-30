import { createBrowserStore, useStored } from './browserStore';

/** What was typed to get to the source page. */
export interface TypedName {
  name: string;
  /** The surgery that the name found, or null to go on with a name that isn't on the list. */
  surgeryId: string | null;
}

/** Kept in this tab and never in an address, because addresses end up in logs. */
const store = createBrowserStore<TypedName | null>({
  key: 'typed-surgery-name',
  storage: () => sessionStorage,
  restore: (stored) => (isTypedName(stored) ? stored : null),
});

export function useTypedName(): TypedName | null {
  return useStored(store);
}

export function keepTypedName(typed: TypedName | null) {
  store.write(typed);
}

/** The page on which a clinic chooses what its guide is made from. */
export function sourcePagePath(surgeryId: string | null): string {
  return surgeryId ? `/guides/new?surgery=${encodeURIComponent(surgeryId)}` : '/guides/new';
}

function isTypedName(stored: unknown): stored is TypedName {
  const { name, surgeryId } = (stored ?? {}) as Partial<TypedName>;
  return typeof name === 'string' && (surgeryId === null || typeof surgeryId === 'string');
}
