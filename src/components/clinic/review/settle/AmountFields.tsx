'use client';

import { useState } from 'react';
import { Amount } from '@/types/clinicGuide';
import { inputClass, labelClass } from '../../fieldStyles';
import { isPlainNumber, NumberBox, NumberLimits } from './NumberBox';

/** The longest time that a recovery sheet could mean. */
const TIME_LIMITS: Record<string, NumberLimits> = {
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

const NUMBER_FIELDS: Record<Exclude<Amount, 'time'>, NumberFieldSettings> = {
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

interface AmountFieldProps {
  asksFor: Amount;
  /** Gets the words for the line, '' while a box has a mistake in it, or null if nothing is typed. */
  onChange: (words: string | null) => void;
}

/** Starts empty: the app never proposes a number. */
export function AmountField({ asksFor, onChange }: AmountFieldProps) {
  if (asksFor === 'time') return <TimeField onChange={onChange} />;
  return <NumberField {...NUMBER_FIELDS[asksFor]} onChange={onChange} />;
}

type NumberFieldProps = NumberFieldSettings & Pick<AmountFieldProps, 'onChange'>;

function NumberField({ label, suffix, limits, inWords, onChange }: NumberFieldProps) {
  const [number, setNumber] = useState('');

  function change(typed: string) {
    setNumber(typed);
    if (typed === '') return onChange(null);
    onChange(isPlainNumber(typed, limits) ? inWords(typed) : '');
  }

  return (
    <label className={labelClass}>
      {label}
      <span className="flex items-center gap-2 font-normal">
        <NumberBox value={number} limits={limits} onChange={change} />
        {suffix}
      </span>
    </label>
  );
}

function TimeField({ onChange }: Pick<AmountFieldProps, 'onChange'>) {
  const [time, setTime] = useState({ number: '', unit: '' });
  const limitsOf = (unit: string) => TIME_LIMITS[unit] ?? TIME_LIMITS.days;

  function change(changes: Partial<typeof time>) {
    const { number, unit } = { ...time, ...changes };
    setTime({ number, unit });
    if (number === '' && unit === '') return onChange(null);
    const isFilledIn = unit !== '' && isPlainNumber(number, limitsOf(unit));
    // "1 week", but "2 weeks"
    onChange(isFilledIn ? `${number} ${number === '1' ? unit.slice(0, -1) : unit}` : '');
  }

  return (
    <fieldset>
      <legend className={labelClass}>How long after surgery</legend>
      <div className="flex gap-2">
        <NumberBox
          aria-label="Number"
          value={time.number}
          limits={limitsOf(time.unit)}
          unit={time.unit}
          onChange={(number) => change({ number })}
        />
        <select
          required
          aria-label="Unit"
          className={`${inputClass} max-w-36 min-w-32`}
          value={time.unit}
          onChange={(event) => change({ unit: event.target.value })}
        >
          <option value="" disabled>
            Unit
          </option>
          {Object.keys(TIME_LIMITS).map((unit) => (
            <option key={unit}>{unit}</option>
          ))}
        </select>
      </div>
    </fieldset>
  );
}
