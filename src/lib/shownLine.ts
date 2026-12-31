import { GuideLine } from '@/types/clinicGuide';

/** What the page shows of a line, for a change to say which line it was made for. */
export function asShown({ text, topic, actionLevel, option }: GuideLine): GuideLine {
  return { text, topic, actionLevel, option };
}

/** Its id doesn't say so: a new line can have the id of a deleted one. */
export function isStillAsShown(line: GuideLine, was: GuideLine): boolean {
  const names = Object.keys(asShown(was)) as (keyof GuideLine)[];
  return names.every((name) => line[name] === was[name]);
}
