/**
 * "December 25, 2026" from a date with no time, and "November 2023" from "2023-11".
 * Read as UTC, it is the same day everywhere.
 */
export function longDate(isoDate: string): string {
  const hasDay = isoDate.length > 'YYYY-MM'.length;
  return new Date(isoDate).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: hasDay ? 'numeric' : undefined,
    timeZone: 'UTC',
  });
}
