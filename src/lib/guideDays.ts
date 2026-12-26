import { GuideLine } from '@/types/patientGuide';

const DAY_OF_SURGERY = 0;
const LAST_DAY_OF_FIRST_WEEK = 7;

export function appliesOn(day: number, line: GuideLine): boolean {
  return (line.firstDay ?? day) <= day && day <= (line.lastDay ?? day);
}

/** "Day of surgery", "1 day after surgery", "2 to 7 days after surgery". */
export function daysLabel(firstDay: number, lastDay = firstDay): string {
  if (lastDay === DAY_OF_SURGERY) return 'Day of surgery';
  if (firstDay === lastDay) return daysAfterSurgery(lastDay);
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
  return start === DAY_OF_SURGERY ? null : `From ${daysAfterSurgery(start)}`;
}

export function startsInFirstWeek(line: GuideLine): boolean {
  return (line.firstDay ?? DAY_OF_SURGERY) <= LAST_DAY_OF_FIRST_WEEK;
}

function daysAfterSurgery(day: number): string {
  return `${day} ${day === 1 ? 'day' : 'days'} after surgery`;
}
