import { Amount } from '@/types/clinicGuide';
import { isPlainNumber, NumberLimits } from './NumberBox';

/** What is in the boxes for one amount, right or wrong. */
export interface TypedAmount {
  /** One of the amounts that the lines give now, or `ANOTHER_AMOUNT`. Null if none is chosen. */
  choice: string | null;
  number: string;
  /** Of a time, such as "weeks". */
  unit: string;
}

export const EMPTY_AMOUNT: TypedAmount = { choice: null, number: '', unit: '' };
export const ANOTHER_AMOUNT = 'another';

/** The longest time that a recovery sheet could mean. */
export const TIME_LIMITS: Record<string, NumberLimits> = {
  hours: { min: 1, max: 168 },
  days: { min: 1, max: 365 },
  weeks: { min: 1, max: 104 },
  months: { min: 1, max: 24 },
};

interface NumberFieldSettings {
  label: string;
  suffix: string;
  limits: NumberLimits;
  /** What goes into the line. */
  inWords: (number: string) => string;
}

export const NUMBER_FIELDS: Record<Exclude<Amount, 'time'>, NumberFieldSettings> = {
  pounds: {
    label: 'The most they may lift',
    suffix: 'lb',
    limits: { min: 1, max: 500 },
    inWords: (number) => `${number} lb`,
  },
  temperature: {
    label: 'Temperature',
    suffix: '°F',
    limits: { min: 97, max: 106, hasTenths: true }, // keeps out °C
    inWords: (number) => `${number}°F`,
  },
  times_a_day: {
    label: 'How often',
    suffix: 'times a day',
    limits: { min: 1, max: 24 },
    inWords: (number) => (number === '1' ? 'once a day' : `${number} times a day`),
  },
};

export function timeLimitsOf(unit: string): NumberLimits {
  return TIME_LIMITS[unit] ?? TIME_LIMITS.days;
}

/** The words for the line, or null while something is missing or wrong. */
export function amountInWords(asksFor: Amount, typed: TypedAmount): string | null {
  const { choice, number, unit } = typed;
  if (choice !== null && choice !== ANOTHER_AMOUNT) return choice;
  if (asksFor === 'time') return timeInWords(number, unit);
  const { limits, inWords } = NUMBER_FIELDS[asksFor];
  return isPlainNumber(number, limits) ? inWords(number) : null;
}

/** "1 week", but "2 weeks". */
function timeInWords(number: string, unit: string): string | null {
  if (unit === '' || !isPlainNumber(number, timeLimitsOf(unit))) return null;
  return `${number} ${number === '1' ? unit.slice(0, -1) : unit}`;
}

/** A unit alone doesn't count: nobody can take it back, and it says nothing. */
export function hasAnswer({ choice, number }: TypedAmount): boolean {
  return number !== '' || (choice !== null && choice !== ANOTHER_AMOUNT);
}
