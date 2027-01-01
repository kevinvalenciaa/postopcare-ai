import { useSyncExternalStore } from 'react';

const neverChanges = () => () => {};
const readTimeZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone;

/** "January 1 at 1:20 PM EST" where the reader is. The server can't know that, and says it in UTC. */
export function useLocalTime(isoTime: string): string {
  const timeZone = useSyncExternalStore(neverChanges, readTimeZone, () => 'UTC');
  return new Date(isoTime).toLocaleString('en-US', {
    month: 'long',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    timeZone,
    timeZoneName: 'short',
  });
}
