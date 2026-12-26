import { PastedSheet } from '@/types/clinicGuide';
import { hintClass, inputClass, labelClass } from './fieldStyles';

// The API takes the same ones. See PhoneNumber in src/backend/api/guides.py.
const PHONE_PATTERN = String.raw`([\s\(\)+.\-]*\d){7,}[\s\(\)+.\-]*((ext\.?|Ext\.?|x|X|#)\s*\d+)?\s*`;
const MAX_PHONE_LENGTH = 40;

type Phones = Pick<PastedSheet, 'daytimePhone' | 'afterHoursPhone'>;

interface PhoneFieldsProps extends Phones {
  onChange: (phones: Partial<Phones>) => void;
}

export function PhoneFields({ daytimePhone, afterHoursPhone, onChange }: PhoneFieldsProps) {
  return (
    <div>
      <div className="grid gap-4 sm:grid-cols-2">
        <PhoneField
          label="Daytime phone"
          value={daytimePhone}
          onChange={(phone) => onChange({ daytimePhone: phone })}
        />
        <PhoneField
          label="After-hours phone"
          value={afterHoursPhone}
          onChange={(phone) => onChange({ afterHoursPhone: phone })}
        />
      </div>
      <p id="phones-hint" className={hintClass}>
        Your clinic’s numbers, for patients to call. Each needs at least 7 digits, not counting an
        extension. You can leave them empty for now.
      </p>
    </div>
  );
}

interface PhoneFieldProps {
  label: string;
  value: string;
  onChange: (phone: string) => void;
}

function PhoneField({ label, value, onChange }: PhoneFieldProps) {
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
        aria-describedby="phones-hint"
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}
