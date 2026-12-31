import { Amount } from '@/types/clinicGuide';
import { inputClass, labelClass } from '../../fieldStyles';
import { NUMBER_FIELDS, TIME_LIMITS, timeLimitsOf, TypedAmount } from './amounts';
import { NumberBox } from './NumberBox';

interface AmountFieldProps {
  asksFor: Amount;
  typed: TypedAmount;
  onChange: (changes: Partial<TypedAmount>) => void;
}

/** Starts empty: the app never proposes a number. */
export function AmountField({ asksFor, typed, onChange }: AmountFieldProps) {
  if (asksFor === 'time') return <TimeField typed={typed} onChange={onChange} />;
  const { label, suffix, limits } = NUMBER_FIELDS[asksFor];
  return (
    <label className={labelClass}>
      {label}
      <span className="flex items-center gap-2 font-normal">
        <NumberBox
          value={typed.number}
          limits={limits}
          onChange={(number) => onChange({ number })}
        />
        {suffix}
      </span>
    </label>
  );
}

function TimeField({ typed: { number, unit }, onChange }: Omit<AmountFieldProps, 'asksFor'>) {
  return (
    <fieldset>
      <legend className={labelClass}>How long after surgery</legend>
      <div className="flex gap-2">
        <NumberBox
          aria-label="Number"
          value={number}
          limits={timeLimitsOf(unit)}
          unit={unit}
          onChange={(changed) => onChange({ number: changed })}
        />
        <select
          required
          aria-label="Unit"
          className={`${inputClass} max-w-36 min-w-32`}
          value={unit}
          onChange={(event) => onChange({ unit: event.target.value })}
        >
          <option value="" disabled>
            Unit
          </option>
          {Object.keys(TIME_LIMITS).map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
      </div>
    </fieldset>
  );
}
