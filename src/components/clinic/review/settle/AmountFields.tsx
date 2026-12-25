'use client';

import { useState } from 'react';
import { Amount } from '@/types/clinicGuide';
import { inputClass, labelClass } from '../../fieldStyles';

const TIME_UNITS = ['hours', 'days', 'weeks', 'months'];

interface NumberFieldSettings {
  label: string;
  suffix: string;
  min: number;
  max: number;
  step?: string;
  /** What goes into the line. */
  inWords: (number: string) => string;
}

const NUMBER_FIELDS: Record<Exclude<Amount, 'time'>, NumberFieldSettings> = {
  pounds: {
    label: 'The most they may lift',
    suffix: 'lb',
    min: 1,
    max: 500,
    inWords: (number) => `${number} lb`,
  },
  temperature: {
    label: 'Temperature',
    suffix: '°F',
    min: 97, // keeps out °C
    max: 106,
    step: '0.1',
    inWords: (number) => `${number}°F`,
  },
  times_a_day: {
    label: 'How often',
    suffix: 'times a day',
    min: 1,
    max: 24,
    inWords: (number) => (number === '1' ? 'once a day' : `${number} times a day`),
  },
};

interface AmountFieldProps {
  asksFor: Amount;
  /** Gets the words for the line, or '' while a box is empty. */
  onChange: (words: string) => void;
}

/** Starts empty: the app never proposes a number. */
export function AmountField({ asksFor, onChange }: AmountFieldProps) {
  if (asksFor === 'time') return <TimeField onChange={onChange} />;
  return <NumberField {...NUMBER_FIELDS[asksFor]} onChange={onChange} />;
}

type NumberFieldProps = NumberFieldSettings & Pick<AmountFieldProps, 'onChange'>;

function NumberField({ label, suffix, inWords, onChange, ...limits }: NumberFieldProps) {
  return (
    <label className={labelClass}>
      {label}
      <span className="flex items-center gap-2 font-normal">
        <input
          type="number"
          inputMode="decimal"
          required
          className={`${inputClass} max-w-24`}
          {...limits}
          onChange={({ target }) => onChange(target.value && inWords(target.value))}
        />
        {suffix}
      </span>
    </label>
  );
}

function TimeField({ onChange }: Pick<AmountFieldProps, 'onChange'>) {
  const [time, setTime] = useState({ number: '', unit: '' });

  function change(changes: Partial<typeof time>) {
    const { number, unit } = { ...time, ...changes };
    setTime({ number, unit });
    // "1 week", but "2 weeks"
    onChange(number && unit && `${number} ${number === '1' ? unit.slice(0, -1) : unit}`);
  }

  return (
    <fieldset>
      <legend className={labelClass}>How long after surgery</legend>
      <div className="flex gap-2">
        <input
          type="number"
          inputMode="numeric"
          required
          min={1}
          max={365}
          aria-label="Number"
          className={`${inputClass} max-w-24`}
          value={time.number}
          onChange={(event) => change({ number: event.target.value })}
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
          {TIME_UNITS.map((unit) => (
            <option key={unit}>{unit}</option>
          ))}
        </select>
      </div>
    </fieldset>
  );
}
