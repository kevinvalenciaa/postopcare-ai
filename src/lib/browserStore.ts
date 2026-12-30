import { useSyncExternalStore } from 'react';

interface BrowserStoreOptions<Value> {
  key: string;
  /** A function, because the server has no storage. */
  storage: () => Storage;
  /** Makes a value of what was stored, which is null at first and could be anything. */
  restore: (stored: unknown) => Value;
}

export interface BrowserStore<Value> {
  read: () => Value;
  write: (value: Value) => void;
  subscribe: (notify: () => void) => () => void;
  /** What the server shows, which knows nothing about this browser. */
  empty: Value;
}

/** One value that this browser keeps. If it can't be stored, it lasts until the page is closed. */
export function createBrowserStore<Value>({
  key,
  storage,
  restore,
}: BrowserStoreOptions<Value>): BrowserStore<Value> {
  const empty = restore(null);
  const listeners = new Set<() => void>();
  let unsaved: string | null = null;
  // The same text has to give the same object, or React would render without end.
  let lastRead = { text: null as string | null, value: empty };

  function readText(): string | null {
    if (unsaved !== null) return unsaved;
    try {
      return storage().getItem(key);
    } catch {
      return null;
    }
  }

  return {
    empty,
    read() {
      const text = readText();
      if (text !== lastRead.text) lastRead = { text, value: restore(parsed(text)) };
      return lastRead.value;
    },
    write(value) {
      const text = JSON.stringify(value);
      try {
        storage().setItem(key, text);
        unsaved = null;
      } catch {
        unsaved = text; // storage is off or full
      }
      listeners.forEach((notify) => notify());
    },
    subscribe(notify) {
      listeners.add(notify);
      window.addEventListener('storage', notify); // a change in another tab
      return () => {
        listeners.delete(notify);
        window.removeEventListener('storage', notify);
      };
    },
  };
}

export function useStored<Value>({ subscribe, read, empty }: BrowserStore<Value>): Value {
  return useSyncExternalStore(subscribe, read, () => empty);
}

function parsed(text: string | null): unknown {
  if (text === null) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
