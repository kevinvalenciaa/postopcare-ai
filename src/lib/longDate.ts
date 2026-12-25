/** "December 25, 2026" from a date with no time. Read as UTC, it is the same day everywhere. */
export function longDate(isoDate: string): string {
  return new Date(isoDate).toLocaleDateString('en-US', { dateStyle: 'long', timeZone: 'UTC' });
}
