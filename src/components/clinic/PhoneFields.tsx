import { useId } from 'react';
import { Phones } from '@/types/clinicGuide';
import { hintClass, inputClass, labelClass } from './fieldStyles';

// The API takes the same ones. See PhoneNumber in src/backend/api/typed_text.py.
const PHONE_PATTERN = String.raw`([\s\(\)+.\-]*\d){7,}[\s\(\)+.\-]*((ext\.?|Ext\.?|x|X|#)\s*\d+)?\s*`;
const DIGITS_NEEDED = 'Each needs at least 7 digits, not counting an extension.';
const MAX_PHONE_LENGTH = 40;

interface PhoneFieldsProps extends Phones {
  hint: string;
  onChange: (phones: Partial<Phones>) => void;
}

export function PhoneFields({ daytimePhone, afterHoursPhone, hint, onChange }: PhoneFieldsProps) {
  const hintId = useId();
  return (
    <div>
      <div className="grid gap-4 sm:grid-cols-2">
        <PhoneField
          label="Daytime phone"
          value={daytimePhone}
          describedBy={hintId}
          onChange={(phone) => onChange({ daytimePhone: phone })}
        />
        <PhoneField
          label="After-hours phone"
          value={afterHoursPhone}
          describedBy={hintId}
          onChange={(phone) => onChange({ afterHoursPhone: phone })}
        />
      </div>
      <p id={hintId} className={hintClass}>
        {hint} {DIGITS_NEEDED}
      </p>
    </div>
  );
}

interface PhoneFieldProps {
  label: string;
  value: string;
  describedBy: string;
  onChange: (phone: string) => void;
}

function PhoneField({ label, value, describedBy, onChange }: PhoneFieldProps) {
  return (
    <label className={labelClass}>
      {label}
      <input
        type="tel"
        className={inputClass}
        value={value}
        maxLength={MAX_PHONE_LENGTH}
        pattern={PHONE_PATTERN}
        title="A phone number needs at least 7 digits, not counting an extension, such as 402-555-0136 ext. 12."
        aria-describedby={describedBy}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}
