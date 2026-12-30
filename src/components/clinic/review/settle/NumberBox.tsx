import { inputClass } from '../../fieldStyles';

export interface NumberLimits {
  min: number;
  max: number;
  /** Takes one decimal place, as in "100.4". */
  hasTenths?: boolean;
}

interface NumberBoxProps {
  /** What is typed, right or wrong. */
  value: string;
  limits: NumberLimits;
  /** What the number counts, such as "weeks". */
  unit?: string;
  onChange: (typed: string) => void;
  'aria-label'?: string;
}

/** Not type="number": that takes "1e1" and "010", and patients would read them as typed. */
export function NumberBox({ value, limits, unit, onChange, ...props }: NumberBoxProps) {
  const mistake = value === '' || isPlainNumber(value, limits) ? '' : askFor(limits, unit);
  return (
    <input
      ref={(input) => {
        input?.setCustomValidity(mistake);
      }}
      type="text"
      inputMode={limits.hasTenths ? 'decimal' : 'numeric'}
      autoComplete="off"
      required
      className={`${inputClass} max-w-24`}
      value={value}
      onChange={(event) => onChange(event.target.value.trim())}
      {...props}
    />
  );
}

export function isPlainNumber(typed: string, { min, max, hasTenths }: NumberLimits): boolean {
  const pattern = hasTenths ? /^[1-9]\d*(\.\d)?$/ : /^[1-9]\d*$/;
  return pattern.test(typed) && min <= Number(typed) && Number(typed) <= max;
}

function askFor({ min, max, hasTenths }: NumberLimits, unit?: string): string {
  const number = hasTenths ? 'a number' : 'a whole number';
  return `Type ${number}${unit ? ` of ${unit}` : ''} from ${min} to ${max}, in digits only.`;
}
