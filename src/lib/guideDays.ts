import { GuideLine } from '@/types/patientGuide';

const DAY_OF_SURGERY = 0;
const DAYS_IN_WEEK = 7;

export function appliesOn(day: number, line: GuideLine): boolean {
  return !startsAfter(day, line) && day <= (line.lastDay ?? day);
}

export function startsAfter(day: number, line: GuideLine): boolean {
  return (line.firstDay ?? DAY_OF_SURGERY) > day;
}

/** "Day of surgery", "1 week after surgery", "2 to 7 days after surgery". */
export function daysLabel(firstDay: number, lastDay = firstDay): string {
  if (lastDay === DAY_OF_SURGERY) return 'Day of surgery';
  if (firstDay === lastDay) return timeAfterSurgery(lastDay);
  if (firstDay === DAY_OF_SURGERY && lastDay === 1) return 'Day of surgery and the day after';
  if (firstDay === DAY_OF_SURGERY) return `Day of surgery to ${daysAfterSurgery(lastDay)}`;
  return `${firstDay} to ${daysAfterSurgery(lastDay)}`;
}

/** When a line applies, or null if it always does or says it in hours. */
export function whenLabel({
  firstDay,
  lastDay,
  isTimedInHours,
}: Pick<GuideLine, 'firstDay' | 'lastDay' | 'isTimedInHours'>): string | null {
  if (isTimedInHours) return null;
  const start = firstDay ?? DAY_OF_SURGERY;
  if (lastDay !== null) return daysLabel(start, lastDay);
  return start === DAY_OF_SURGERY ? null : `From ${timeAfterSurgery(start)}`;
}

/** "For 1 week" is day 0 to 6, so what starts on day 7 is for the second week. */
export function startsInFirstWeek(line: GuideLine): boolean {
  return (line.firstDay ?? DAY_OF_SURGERY) < DAYS_IN_WEEK;
}

/** In whole weeks where it can be. */
function timeAfterSurgery(day: number): string {
  if (day % DAYS_IN_WEEK !== 0) return daysAfterSurgery(day);
  const weeks = day / DAYS_IN_WEEK;
  return `${weeks} ${weeks === 1 ? 'week' : 'weeks'} after surgery`;
}

function daysAfterSurgery(day: number): string {
  return `${day} ${day === 1 ? 'day' : 'days'} after surgery`;
}
