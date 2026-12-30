import { useCallback, useSyncExternalStore } from 'react';

const MS_PER_DAY = 86_400_000;
const CLOCK_CHECK_MS = 60_000;

/** Dates chosen on this visit, for a browser that refuses to store them. */
const chosenDates = new Map<string, string>();
const listeners = new Set<() => void>();

/** The surgery date as YYYY-MM-DD, or '' if none is set. It is kept on this device only. */
export function useSurgeryDate(slug: string): [string, (date: string) => void] {
  const readDate = useCallback(() => chosenDates.get(slug) ?? readStoredDate(slug), [slug]);
  const date = useSyncExternalStore(subscribeToDates, readDate, () => '');
  const setDate = useCallback(
    (newDate: string) => {
      chosenDates.set(slug, newDate);
      storeDate(slug, newDate);
      listeners.forEach((notify) => notify());
    },
    [slug]
  );
  return [date, setDate];
}

/** Today as YYYY-MM-DD on this device's calendar. Changes at midnight on a page left open. */
export function useToday(): string {
  return useSyncExternalStore(subscribeToClock, readToday, () => '');
}

export function daysBetween(earlier: string, later: string): number {
  return (Date.parse(later) - Date.parse(earlier)) / MS_PER_DAY;
}

/** The date some days after another, such as "January 5". */
export function dateAfter(date: string, days: number): string {
  return new Date(Date.parse(date) + days * MS_PER_DAY).toLocaleDateString('en-US', {
    month: 'long',
    day: 'numeric',
    timeZone: 'UTC',
  });
}

function subscribeToDates(notify: () => void) {
  listeners.add(notify);
  return () => listeners.delete(notify);
}

function subscribeToClock(notify: () => void) {
  const timer = setInterval(notify, CLOCK_CHECK_MS);
  // Phones pause timers in the background, so check again when the page is back in view.
  document.addEventListener('visibilitychange', notify);
  return () => {
    clearInterval(timer);
    document.removeEventListener('visibilitychange', notify);
  };
}

export function readToday(): string {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
}

function storageKey(slug: string): string {
  return `surgery-date:${slug}`;
}

function readStoredDate(slug: string): string {
  try {
    return localStorage.getItem(storageKey(slug)) ?? '';
  } catch {
    return '';
  }
}

function storeDate(slug: string, date: string) {
  try {
    localStorage.setItem(storageKey(slug), date);
  } catch {
    // Storage is off in this browser. The date still works until the page is closed.
  }
}
